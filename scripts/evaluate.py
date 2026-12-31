"""Global chronological OULAD evaluation: popularity, Item-CF, TF-IDF, and hybrid."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
K = 10
MAX_USERS = 600
LAMBDA = 0.72
TOP_NEIGHBORS = 24


def metric_at_k(ranked: list[int], relevant: set[int]) -> dict[str, float]:
    hits = [int(item in relevant) for item in ranked[:K]]
    first = next((position + 1 for position, hit in enumerate(hits) if hit), None)
    dcg = sum(hit / np.log2(position + 2) for position, hit in enumerate(hits))
    ideal = sum(1 / np.log2(position + 2) for position in range(min(K, len(relevant))))
    return {
        "precision": sum(hits) / K,
        "recall": sum(hits) / max(1, len(relevant)),
        "ndcg": dcg / ideal if ideal else 0,
        "hit_rate": float(any(hits)),
        "mrr": 1 / first if first else 0,
    }


def minmax(values: np.ndarray) -> np.ndarray:
    low, high = float(np.min(values)), float(np.max(values))
    return (values - low) / (high - low) if high > low else np.zeros_like(values)


def main() -> None:
    data = pd.read_csv(DATA / "interactions.csv")
    item_table = pd.read_csv(DATA / "items.csv").drop_duplicates("id_site").copy()
    data["id_site"] = data.id_site.astype(str)
    data["user_key"] = data.user_key.astype(str)
    data["last_day"] = pd.to_numeric(data.last_day, errors="coerce")
    item_table["id_site"] = item_table.id_site.astype(str)
    item_table = item_table.set_index("id_site")
    sites = sorted(set(item_table.index) & set(data.id_site))
    data = data[data.id_site.isin(sites)].copy()
    users = sorted(data.user_key.unique())
    user_index = {key: i for i, key in enumerate(users)}
    item_index = {key: i for i, key in enumerate(sites)}

    # OULAD days are relative to a course presentation. Use one shared cutoff
    # per module/presentation, never a separate split for each learner.
    course_cols = ["code_module", "code_presentation"]
    item_groups = item_table.reindex(sites)[course_cols].fillna("unknown").astype(str)
    data = data.merge(item_groups.reset_index(), on="id_site", how="inner")
    cutoffs_series = data.groupby(course_cols, dropna=False).last_day.quantile(.8)
    cutoff_map = {(str(a), str(b)): float(cutoffs_series.loc[(a, b)])
                  for a, b in cutoffs_series.index}
    data["global_cutoff"] = [cutoff_map[(str(a), str(b))]
                             for a, b in zip(data.code_module, data.code_presentation)]
    train = data[data.last_day <= data.global_cutoff].copy()
    test = data[data.last_day > data.global_cutoff].copy()

    rows = train.user_key.map(user_index).to_numpy()
    cols = train.id_site.map(item_index).to_numpy()
    values = np.log1p(train.clicks.astype(float).to_numpy()).astype(np.float32)
    matrix = csr_matrix((values, (rows, cols)), shape=(len(users), len(sites)), dtype=np.float32)
    item_user = matrix.T.tocsr()
    norms = np.sqrt(np.asarray(item_user.multiply(item_user).sum(axis=1)).ravel())
    inv_norms = np.divide(1, norms, out=np.zeros_like(norms), where=norms > 0)
    item_user = item_user.multiply(inv_norms[:, None]).tocsr()

    neighbors: list[list[tuple[int, float]]] = [[] for _ in sites]
    for start in range(0, len(sites), 128):
        stop = min(start + 128, len(sites))
        similarity = (item_user[start:stop] @ item_user.T).toarray()
        for local, scores in enumerate(similarity):
            source = start + local
            scores[source] = 0
            take = min(TOP_NEIGHBORS, len(scores))
            indexes = np.argpartition(scores, -take)[-take:]
            indexes = indexes[np.argsort(scores[indexes])[::-1]]
            neighbors[source] = [(int(i), float(scores[i])) for i in indexes if scores[i] > 0]
        print(f"Similarités train-only : {stop}/{len(sites)} items", flush=True)

    site_meta = item_table.reindex(sites)
    modules = site_meta.code_module.fillna("unknown").astype(str).to_numpy()
    presentations = site_meta.code_presentation.fillna("unknown").astype(str).to_numpy()
    categories = site_meta.activity_type.fillna("unknown").astype(str).to_numpy()
    category_counts = {name: int(np.sum(categories == name)) for name in set(categories)}
    groups: dict[tuple[str, str], list[int]] = {}
    for item in range(len(sites)):
        groups.setdefault((modules[item], presentations[item]), []).append(item)

    # TF-IDF baseline uses only public item metadata, never learner attributes.
    def meta_token(value: object) -> str:
        if pd.isna(value) or str(value).strip() in {"", "?", "nan"}:
            return "unknown"
        return str(value).strip().lower().replace(" ", "_")

    content_text = []
    for _, row in site_meta.iterrows():
        week_from = pd.to_numeric(pd.Series([row.get("week_from")]), errors="coerce").iloc[0]
        week_to = pd.to_numeric(pd.Series([row.get("week_to")]), errors="coerce").iloc[0]
        start_week = "unknown" if pd.isna(week_from) else f"week_{int(week_from)}"
        end_week = "unknown" if pd.isna(week_to) else f"week_{int(week_to)}"
        content_text.append(" ".join([
            f"module_{meta_token(row.get('code_module'))}",
            f"presentation_{meta_token(row.get('code_presentation'))}",
            f"activity_{meta_token(row.get('activity_type'))}", start_week, end_week,
        ]))
    tfidf = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", lowercase=True)
    content_vectors = tfidf.fit_transform(content_text)

    popularity = np.asarray(matrix.sum(axis=0)).ravel()
    total_popularity = max(1.0, float(popularity.sum()))
    test_by_user = {key: frame for key, frame in test.groupby("user_key", sort=False)}
    eligible: list[tuple[int, tuple[str, str], set[int], np.ndarray]] = []
    for key in users:
        user = user_index[key]
        seen = set(matrix.getrow(user).indices)
        if len(seen) < 4 or key not in test_by_user:
            continue
        seen_meta = site_meta.iloc[list(seen)].dropna(subset=course_cols)
        if seen_meta.empty:
            continue
        mode_row = seen_meta.groupby(course_cols).size().sort_values(ascending=False).index[0]
        mode = (str(mode_row[0]), str(mode_row[1]))
        candidates = np.setdiff1d(np.asarray(groups.get(mode, []), dtype=int),
                                  np.fromiter(seen, dtype=int))
        heldout = test_by_user[key]
        relevant = {item_index[s] for s, mod, pres in zip(
            heldout.id_site, heldout.code_module, heldout.code_presentation)
            if str(mod) == mode[0] and str(pres) == mode[1] and s in item_index}
        relevant &= set(int(item) for item in candidates)
        if candidates.size and relevant:
            eligible.append((user, mode, relevant, candidates))

    rng = np.random.default_rng(2026)
    if len(eligible) > MAX_USERS:
        chosen = sorted(rng.choice(len(eligible), MAX_USERS, replace=False).tolist())
        eligible = [eligible[i] for i in chosen]

    method_names = ("popularity", "item_cf", "tfidf_content", "hybrid_mmr", "hybrid_pop_weighted")
    metrics = {name: {key: [] for key in ("precision", "recall", "ndcg", "hit_rate", "mrr")}
               for name in method_names}
    recommendations: dict[str, list[list[int]]] = {name: [] for name in method_names}
    latency: list[float] = []

    for user, _, relevant, candidates in eligible:
        seen = matrix.getrow(user).indices
        cf = np.zeros(len(sites), dtype=np.float32)
        for item in seen:
            for neighbor, similarity in neighbors[item]:
                cf[neighbor] += similarity

        type_preference: dict[str, float] = {}
        for item in seen:
            type_preference[categories[item]] = type_preference.get(categories[item], 0) + 1
        type_total = max(1.0, sum(type_preference.values()))
        category_content = np.asarray([type_preference.get(categories[item], 0) / type_total
                                       for item in candidates])
        seen_weights = np.log1p(matrix.getrow(user).data.astype(float))
        profile = content_vectors[seen].T @ seen_weights
        content_scores = np.asarray(content_vectors[candidates] @ profile).ravel()
        if np.linalg.norm(profile):
            content_scores /= np.linalg.norm(profile)

        pop_scores = popularity[candidates]
        cf_scores = cf[candidates]
        pop_rank = sorted((int(i) for i in candidates), key=lambda i: popularity[i], reverse=True)[:K]
        cf_rank = sorted((int(i) for i in candidates), key=lambda i: cf[i], reverse=True)[:K]
        tfidf_rank = [int(candidates[i]) for i in np.argsort(content_scores)[::-1][:K]]

        relevance = (.66 * minmax(cf_scores) + .22 * minmax(category_content)
                     + .12 * minmax(pop_scores))
        score_by_item = {int(item): float(score) for item, score in zip(candidates, relevance)}
        remaining = set(score_by_item)
        hybrid_rank: list[int] = []
        started = time.perf_counter()
        while remaining and len(hybrid_rank) < K:
            best_item, best_score = None, -float("inf")
            for item in remaining:
                neighbor_map = dict(neighbors[item])
                pair_sim = max((neighbor_map.get(previous, 0.0) for previous in hybrid_rank), default=0.0)
                mmr_score = LAMBDA * score_by_item[item] - (1 - LAMBDA) * pair_sim
                if mmr_score > best_score:
                    best_item, best_score = item, mmr_score
            if best_item is None:
                break
            hybrid_rank.append(best_item)
            remaining.remove(best_item)
        latency.append((time.perf_counter() - started) * 1000)

        # Fixed experimental weights, evaluated on the same holdout. No test-set fitting.
        weighted = .75 * minmax(pop_scores) + .20 * minmax(cf_scores) + .05 * minmax(category_content)
        weighted_rank = [int(candidates[i]) for i in np.argsort(weighted)[::-1][:K]]
        ranked = {"popularity": pop_rank, "item_cf": cf_rank,
                  "tfidf_content": tfidf_rank, "hybrid_mmr": hybrid_rank,
                  "hybrid_pop_weighted": weighted_rank}
        for method, values_ranked in ranked.items():
            score = metric_at_k(values_ranked, relevant)
            for name, value in score.items():
                metrics[method][name].append(value)
            recommendations[method].append(values_ranked)

    def mean(values: list[float]) -> float:
        return float(np.mean(values)) if values else 0.0

    def metric_summary(method: str) -> dict[str, float]:
        return {name: round(mean(values), 5) for name, values in metrics[method].items()}

    def diversity_summary(lists: list[list[int]]) -> dict[str, float]:
        exposed = {item for ranked in lists for item in ranked}
        exposure: dict[str, int] = {}
        ild_values, novelty = [], []
        for ranked in lists:
            for item in ranked:
                exposure[categories[item]] = exposure.get(categories[item], 0) + 1
                novelty.append(-np.log2(max(popularity[item] / total_popularity, 1e-12)))
            pairs = max(1, len(ranked) * (len(ranked) - 1) / 2)
            same_type = sum(categories[a] == categories[b] for i, a in enumerate(ranked)
                            for b in ranked[i + 1:])
            ild_values.append(1 - same_type / pairs)
        total = max(1, sum(exposure.values()))
        parity = min((exposure.get(category, 0) / total) /
                     (count / max(1, len(sites))) for category, count in category_counts.items())
        return {"coverage": round(len(exposed) / max(1, len(sites)), 5),
                "ild_activity_type": round(mean(ild_values), 5),
                "novelty_bits": round(mean(novelty), 5),
                "category_exposure_parity_ratio": round(float(parity), 5)}

    diversity = {method: diversity_summary(recommendations[method]) for method in method_names}
    cutoffs = {f"{module}/{presentation}": int(round(day))
               for (module, presentation), day in cutoff_map.items()}
    result = {
        "protocol": "global chronological cutoff per module/presentation; shared by all learners; 80th percentile of pair last_day; pairs with last_day after cutoff excluded from train",
        "split_scope": "global within each course presentation, not per learner",
        "cutoff_days": cutoffs,
        "users_evaluated": len(eligible),
        "k": K,
        "lambda_mmr": LAMBDA,
        "hybrid": metric_summary("hybrid_mmr"),
        "experimental_pop_weighted": {"weights": [0.75, 0.20, 0.05],
                                      "order": ["popularity", "item_cf", "category"],
                                      "mmr": False, "metrics": metric_summary("hybrid_pop_weighted"),
                                      "diversity": diversity["hybrid_pop_weighted"]},
        "popularity_baseline": metric_summary("popularity"),
        "item_cf_baseline": metric_summary("item_cf"),
        "tfidf_content_baseline": metric_summary("tfidf_content"),
        "baselines": {"popularity": metric_summary("popularity"),
                      "item_cf": metric_summary("item_cf"),
                      "tfidf_content": metric_summary("tfidf_content")},
        "hybrid_diversity": diversity["hybrid_mmr"],
        "popularity_diversity": diversity["popularity"],
        "diversity_by_model": {"popularity": diversity["popularity"],
                               "item_cf": diversity["item_cf"],
                               "tfidf_content": diversity["tfidf_content"],
                               "hybrid_mmr": diversity["hybrid_mmr"]},
        "coverage": diversity["hybrid_mmr"]["coverage"],
        "ild_activity_type": diversity["hybrid_mmr"]["ild_activity_type"],
        "novelty_bits": diversity["hybrid_mmr"]["novelty_bits"],
        "category_exposure_parity_ratio": diversity["hybrid_mmr"]["category_exposure_parity_ratio"],
        "latency_p95_ms": round(float(np.percentile(latency, 95)), 3) if latency else 0,
        "note": "Benchmark offline OULAD; aucune donnée TN/TA ni résultat pédagogique n’est revendiqué.",
    }
    report = ROOT / "reports" / "generated"
    report.mkdir(parents=True, exist_ok=True)
    (report / "evaluation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
