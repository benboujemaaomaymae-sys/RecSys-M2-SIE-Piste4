"""Train a small next-activity classifier locally and aggregate with FedAvg."""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("EDUREC_DATA_DIR", ROOT / "data" / "processed"))
N_CLIENTS = 8
MAX_USERS = 2400
LOCAL_EPOCHS = 3
BATCH_SIZE = 256
LEARNING_RATE = 0.25


def softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.maximum(exp.sum(axis=1, keepdims=True), 1e-12)


def features(history: list[int], n_types: int) -> np.ndarray:
    counts = np.bincount(history, minlength=n_types).astype(np.float32)
    if counts.sum():
        counts /= counts.sum()
    recent = np.zeros(n_types, dtype=np.float32)
    if history:
        recent[history[-1]] = 1.0
    return np.concatenate((counts, recent, np.ones(1, dtype=np.float32)))


def make_examples(frame: pd.DataFrame, n_types: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    train_x, train_y, test_x, test_y = [], [], [], []
    for _, user_frame in frame.groupby("user_key", sort=False):
        sequence = user_frame.sort_values(["last_day", "id_site"]).type_index.astype(int).tolist()
        if len(sequence) < 4:
            continue
        cut = min(len(sequence) - 1, max(2, int(np.floor(len(sequence) * 0.8))))
        for target_pos in range(1, len(sequence)):
            x = features(sequence[:target_pos], n_types)
            if target_pos < cut:
                train_x.append(x)
                train_y.append(sequence[target_pos])
            else:
                test_x.append(x)
                test_y.append(sequence[target_pos])
    width = 2 * n_types + 1
    return (
        np.asarray(train_x, dtype=np.float32).reshape(-1, width),
        np.asarray(train_y, dtype=np.int64),
        np.asarray(test_x, dtype=np.float32).reshape(-1, width),
        np.asarray(test_y, dtype=np.int64),
    )


def train_local(x: np.ndarray, y: np.ndarray, initial: np.ndarray, seed: int) -> np.ndarray:
    weights = initial.copy()
    rng = np.random.default_rng(seed)
    for _ in range(LOCAL_EPOCHS):
        order = rng.permutation(len(y))
        for start in range(0, len(y), BATCH_SIZE):
            idx = order[start:start + BATCH_SIZE]
            batch_x, batch_y = x[idx], y[idx]
            probs = softmax(batch_x @ weights)
            probs[np.arange(len(batch_y)), batch_y] -= 1
            gradient = batch_x.T @ probs / max(1, len(batch_y))
            weights -= LEARNING_RATE * gradient
    return weights


def top1_accuracy(weights: np.ndarray, x: np.ndarray, y: np.ndarray) -> float:
    if not len(y):
        return 0.0
    prediction = np.argmax(x @ weights, axis=1)
    return float(np.mean(prediction == y))


def main() -> None:
    interactions = pd.read_csv(DATA / "interactions.csv")
    items = pd.read_csv(DATA / "items.csv")[ ["id_site", "activity_type"] ].copy()
    interactions["id_site"] = interactions.id_site.astype(str)
    interactions["user_key"] = interactions.user_key.astype(str)
    items["id_site"] = items.id_site.astype(str)
    interactions = interactions.merge(items, on="id_site", how="inner")
    interactions["activity_type"] = interactions.activity_type.fillna("unknown").astype(str)
    types = sorted(interactions.activity_type.unique())
    type_index = {name: i for i, name in enumerate(types)}
    interactions["type_index"] = interactions.activity_type.map(type_index).astype(int)

    users = sorted(interactions.user_key.unique())
    rng = np.random.default_rng(41)
    sampled = rng.choice(users, min(MAX_USERS, len(users)), replace=False)
    sample_set = set(sampled)
    sample = interactions[interactions.user_key.isin(sample_set)].copy()
    clients = np.array_split(sampled, N_CLIENTS)

    train_sets, test_sets, test_labels = [], [], []
    for client_users in clients:
        client = sample[sample.user_key.isin(set(client_users))]
        xtr, ytr, xte, yte = make_examples(client, len(types))
        train_sets.append((xtr, ytr))
        if len(yte):
            test_sets.append(xte)
            test_labels.append(yte)
    total_examples = sum(len(y) for _, y in train_sets)
    if total_examples == 0 or not test_labels:
        raise RuntimeError("Pas assez de séquences d’interactions pour la simulation FedAvg.")

    width = 2 * len(types) + 1
    test_x = np.concatenate(test_sets)
    test_y = np.concatenate(test_labels)
    baseline_counts = np.bincount(np.concatenate([y for _, y in train_sets]), minlength=len(types))
    baseline_accuracy = float(np.mean(test_y == int(np.argmax(baseline_counts))))
    rounds, clip, sigma, delta = 5, 1.0, 2.0, 1e-5
    results = {}
    exported = None
    exported_private = None
    for private in (False, True):
        weights = np.zeros((width, len(types)), dtype=np.float32)
        rng = np.random.default_rng(2026)
        trace = []
        for rnd in range(rounds):
            updates, sizes = [], []
            for client_id, (x, y) in enumerate(train_sets):
                if not len(y):
                    updates.append(np.zeros_like(weights))
                    sizes.append(0)
                    continue
                local = train_local(x, y, weights, seed=100 + 100*rnd + client_id)
                update = local - weights
                if private:
                    norm = float(np.linalg.norm(update))
                    update *= min(1., clip / max(norm, 1e-12))
                updates.append(update)
                sizes.append(len(y))
            if private:
                # Fixed client slots and add/remove adjacency with a zero slot.
                mean = np.mean(np.stack(updates), axis=0)
                mean += rng.normal(0, sigma*clip/len(updates), mean.shape).astype(np.float32)
            else:
                mean = np.average(np.stack(updates), axis=0, weights=sizes)
            weights += mean
            trace.append(round(top1_accuracy(weights, test_x, test_y), 5))
        results["gaussian_client_dp" if private else "fedavg"] = {
            "accuracy_by_round": trace, "accuracy": trace[-1]}
        if not private:
            exported = weights
        else:
            exported_private = weights
    orders = np.arange(2, 257, dtype=float)
    epsilon = float(np.min(rounds*orders/(2*sigma**2) + np.log(1/delta)/(orders-1)))
    result = {
        "method": "FedAvg simulé, classification du prochain type d'activité",
        "clients": len(train_sets), "users_sampled": int(len(sampled)),
        "local_epochs": LOCAL_EPOCHS, "rounds": rounds,
        "train_examples": int(total_examples), "heldout_examples": int(len(test_y)),
        "baseline_majority_accuracy": round(baseline_accuracy, 5),
        "fedavg_accuracy": results["fedavg"]["accuracy"], "results": results,
        "dp": {"unit": "client simulé", "clip_l2": clip, "sigma": sigma,
               "delta": delta, "epsilon_upper_bound": round(epsilon, 3),
               "assumptions": "slots fixes, ajout/retrait d'un client remplacé par zéro, participation complète, bruit gaussien frais",
               "warning": "Simulation à graine publique, métriques non protégées. Aucune garantie de confidentialité pour les fichiers publiés."},
        "limitations": ["simulation sur un ordinateur, aucun appareil TN/TA",
                        "modèles avec et sans bruit exportés pour la démonstration locale",
                        "découpage par séquence pour cette simulation uniquement"]
    }
    report = ROOT / "reports" / "generated"
    report.mkdir(parents=True, exist_ok=True)
    (report / "fedavg_round.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    model_dir = ROOT / "data" / "processed"
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "federated_activity.json").write_text(json.dumps({
        "version": "fedavg-activity-demo-v2", "types": types,
        "weights": exported.tolist(), "private_weights": exported_private.tolist(),
        "source": "simulation OULAD, bruit gaussien expérimental"
    }), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
