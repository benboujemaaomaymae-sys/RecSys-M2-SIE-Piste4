"""Build an item-neighbour model from OULAD; no learner profile is exported."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
TOP_N = 24
CHUNK = 128


def main() -> None:
    pairs = pd.read_csv(DATA / "interactions.csv")
    items = pd.read_csv(DATA / "items.csv").drop_duplicates("id_site").copy()
    pairs["id_site"] = pairs.id_site.astype(str)
    items["id_site"] = items.id_site.astype(str)
    users = sorted(pairs.user_key.astype(str).unique())
    sites = sorted(set(items.id_site) & set(pairs.id_site))
    ui, ii = {u: i for i, u in enumerate(users)}, {s: i for i, s in enumerate(sites)}
    pairs = pairs[pairs.id_site.isin(ii)]
    rows = pairs.user_key.map(ui).to_numpy()
    cols = pairs.id_site.map(ii).to_numpy()
    values = np.log1p(pairs.clicks.astype(float).to_numpy()).astype(np.float32)
    user_item = csr_matrix((values, (rows, cols)), shape=(len(users), len(sites)), dtype=np.float32)
    item_user = user_item.T.tocsr()
    norms = np.sqrt(np.asarray(item_user.multiply(item_user).sum(axis=1)).ravel())
    inv_norms = np.divide(1, norms, out=np.zeros_like(norms), where=norms > 0)
    item_user = item_user.multiply(inv_norms[:, None]).tocsr()

    neighbors: dict[str, list[dict]] = {}
    for start in range(0, len(sites), CHUNK):
        stop = min(start + CHUNK, len(sites))
        similarities = (item_user[start:stop] @ item_user.T).toarray()
        for local, scores in enumerate(similarities):
            item_i = start + local
            scores[item_i] = 0
            take = min(TOP_N, len(scores))
            indexes = np.argpartition(scores, -take)[-take:]
            indexes = indexes[np.argsort(scores[indexes])[::-1]]
            neighbors[sites[item_i]] = [
                {"id": sites[j], "similarity": round(float(scores[j]), 6)}
                for j in indexes if scores[j] > 0
            ]
        print(f"Ressources indexées : {stop}/{len(sites)}", flush=True)

    popularity = np.asarray(user_item.sum(axis=0)).ravel()
    item_meta = items.set_index("id_site")
    catalog = []
    for i, site in enumerate(sites):
        meta = item_meta.loc[site]
        week = pd.to_numeric(pd.Series([meta.get("week_from")]), errors="coerce").iloc[0]
        catalog.append({
            "id": site,
            "title": f"Ressource OULAD {site}",
            "module": str(meta.get("code_module", "")),
            "presentation": str(meta.get("code_presentation", "")),
            "category": str(meta.get("activity_type", "unknown")),
            "week": None if pd.isna(week) else int(week),
            "popularity": round(float(popularity[i]), 6),
        })
    version = "oulad-item-cosine-v1"
    (DATA / "ondevice_catalog.json").write_text(json.dumps({"version": version, "items": catalog}, ensure_ascii=False), encoding="utf-8")
    (DATA / "item_neighbors.json").write_text(json.dumps({"version": version, "neighbors": neighbors}, ensure_ascii=False), encoding="utf-8")
    print(f"Modèle local prêt : {len(catalog)} ressources, top-{TOP_N} voisins par ressource.")


if __name__ == "__main__":
    main()
