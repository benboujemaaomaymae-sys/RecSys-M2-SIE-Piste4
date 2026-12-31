"""OULAD research experiment: temporal SVD, ablations and Gaussian federated updates."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD

ROOT = Path(__file__).resolve().parents[1]
K = 10


def metrics(scores, candidates, relevant):
    order = candidates[np.lexsort((candidates, -scores[candidates]))[:K]]
    hits = np.array([i in relevant for i in order], dtype=float)
    discount = 1 / np.log2(np.arange(len(hits)) + 2)
    ideal = (1 / np.log2(np.arange(min(K, len(relevant))) + 2)).sum()
    return [hits.sum()/K, hits.sum()/len(relevant), float(hits @ discount / ideal)]


def scale(x):
    lo, hi = x.min(), x.max()
    return (x-lo)/(hi-lo) if hi > lo else np.zeros_like(x)


def epsilon_gaussian(sigma, rounds, delta=1e-5):
    # Full participation, add/remove one user, clipped sum, noise std sigma*C.
    orders = np.arange(2, 257, dtype=float)
    return float(np.min(rounds * orders / (2*sigma**2) + np.log(1/delta)/(orders-1)))


def fed_sim(histories, n_items, seed, sigma, rounds=5, dim=8, clip=1.0):
    """Full participation on a fixed public roster. Only global Q is released."""
    rng = np.random.default_rng(seed)
    q = rng.normal(0, .05, (n_items, dim)).astype(np.float32)
    for _ in range(rounds):
        summed = np.zeros_like(q)
        for seen in histories:
            if not len(seen):
                continue
            # One user contributes a full, L2-clipped gradient vector.
            pos = np.asarray(seen, dtype=int)
            neg = rng.integers(n_items, size=len(pos))
            ids = np.concatenate([pos, neg])
            y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
            p = q[pos].mean(axis=0)
            pred = 1 / (1 + np.exp(-np.clip(q[ids] @ p, -20, 20)))
            grad = np.zeros_like(q)
            np.add.at(grad, ids, ((pred-y)[:, None]*p[None,:]/len(ids)).astype(np.float32))
            norm = np.linalg.norm(grad)
            summed += grad * min(1., clip/max(float(norm), 1e-12))
        if sigma:
            summed += rng.normal(0, sigma*clip, q.shape).astype(np.float32)
        q -= 2.0 * summed / max(1, len(histories))
    return q


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="0,1,2")
    parser.add_argument("--users", type=int, default=200)
    args = parser.parse_args()
    seeds = [int(x) for x in args.seeds.split(",")]
    data = pd.read_csv(ROOT/"data/processed/interactions.csv", dtype={"user_key":str,"id_site":str})
    items = pd.read_csv(ROOT/"data/processed/items.csv", dtype={"id_site":str}).drop_duplicates("id_site").set_index("id_site")
    data = data[data.id_site.isin(items.index)].merge(items[["code_module","code_presentation"]], left_on="id_site", right_index=True)
    data["last_day"] = pd.to_numeric(data.last_day, errors="coerce")
    cutoff = data.groupby(["code_module","code_presentation"]).last_day.transform(lambda x: x.quantile(.8))
    train, test = data[data.last_day <= cutoff], data[data.last_day > cutoff]
    users = sorted(data.user_key.unique())
    sites = sorted(set(data.id_site))
    ui, si = {u:i for i,u in enumerate(users)}, {s:i for i,s in enumerate(sites)}
    R = csr_matrix((np.log1p(train.clicks.to_numpy()).astype(np.float32),
                    (train.user_key.map(ui),train.id_site.map(si))), shape=(len(users),len(sites)))
    categories = items.reindex(sites).activity_type.fillna("unknown").astype(str).to_numpy()
    modules = items.reindex(sites).code_module.fillna("unknown").astype(str).to_numpy()
    pres = items.reindex(sites).code_presentation.fillna("unknown").astype(str).to_numpy()
    pop = np.asarray(R.sum(axis=0)).ravel()
    norms = np.sqrt(np.asarray(R.multiply(R).sum(axis=0)).ravel())
    normalized = R.multiply(1/np.maximum(norms,1e-9)).tocsr()
    truth = {ui[u]:set(g.id_site.map(si)) for u,g in test.groupby("user_key")}
    eligible = [u for u,t in truth.items() if R.indptr[u+1]-R.indptr[u] >= 4 and t]
    output = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        svd = TruncatedSVD(n_components=24, random_state=seed)
        latent = svd.fit_transform(R)
        rng.shuffle(eligible)
        chosen = eligible[:args.users]
        # Fixed roster for the illustrative central Gaussian mechanism.
        roster = [R.getrow(u).indices for u in chosen[:64]]
        fed = {sigma:fed_sim(roster,len(sites),seed,sigma) for sigma in (0.,2.)}
        values = {}
        for u in chosen:
            seen = R.getrow(u).indices
            mode = pd.DataFrame({"m":modules[seen],"p":pres[seen]}).value_counts().index[0]
            candidates = np.flatnonzero((modules==mode[0]) & (pres==mode[1]))
            candidates = np.setdiff1d(candidates,seen)
            relevant = truth[u].intersection(candidates)
            if not len(candidates) or not relevant:
                continue
            profile = np.asarray(normalized[:,seen].sum(axis=1)).ravel()
            cf = np.asarray(normalized.T @ profile).ravel()
            cf[seen] = 0
            content = np.array([np.sum(categories[seen]==c) for c in categories],dtype=float)
            a,b,c = scale(pop[candidates]),scale(cf[candidates]),scale(content[candidates])
            hybrid = .50*a + .35*b + .15*c
            def full(local):
                out=np.zeros(len(sites)); out[candidates]=local; return out
            methods = {"popularite":pop,"item_cf":cf,"svd":latent[u] @ svd.components_,
                       "hybride":full(hybrid), "sans_popularite":full(.7*b+.3*c),
                       "sans_cf":full(.75*a+.25*c), "sans_contenu":full(.6*a+.4*b)}
            for sigma,q in fed.items():
                methods["fedmf_sigma_"+str(sigma)] = q @ q[seen].mean(axis=0)
            # MMR uses category equality as the diversity penalty.
            remaining = set(candidates.tolist()); selected = []
            rel = full(hybrid)
            for _ in range(min(K,len(remaining))):
                best = max(remaining,key=lambda i:(.72*rel[i]-.28*int(any(categories[i]==categories[j] for j in selected)),-i))
                selected.append(best); remaining.remove(best)
            for name,score in methods.items():
                values.setdefault(name,[]).append(metrics(score,candidates,relevant))
            # Preserve MMR order by assigning strictly decreasing scores.
            mmr = np.zeros(len(sites)); mmr[selected]=np.arange(len(selected),0,-1)
            values.setdefault("hybride_mmr",[]).append(metrics(mmr,candidates,relevant))
        output.append({"seed":seed,"metrics":{name:dict(zip(["precision","recall","ndcg"],
                         np.mean(v,axis=0).round(5).tolist())) for name,v in values.items()},
                       "evaluated":len(values.get("hybride",[]))})
    summary={}
    for name in output[0]["metrics"]:
        summary[name]={}
        for metric in ("precision","recall","ndcg"):
            vals=[r["metrics"][name][metric] for r in output]
            summary[name][metric]={"mean":round(float(np.mean(vals)),5),"std":round(float(np.std(vals)),5)}
    result={"dataset":"OULAD","split":"80% last_day per module/presentation; shared cutoff",
            "seeds":output,"summary":summary,
            "dp_simulation":{"mechanism":"central Gaussian, full participation, clipped per-user gradients",
              "sigma":2.,"clip":1.,"rounds":5,"delta":1e-5,"epsilon_bound":epsilon_gaussian(2.,5),
              "scope":"global Q only, add/remove user with fixed public roster and denominator; no privacy guarantee for published evaluation metrics or reproducible seeded simulation"},
            "limitations":["offline simulation on one machine","fixed weights, no validation tuning",
             "not deployed in student browser","DP bound assumes fresh private randomness and only release of Q"]}
    out=ROOT/"reports/generated/extended_experiments.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps(result["summary"],indent=2))
    print("Written:",out)


if __name__ == "__main__":
    main()
