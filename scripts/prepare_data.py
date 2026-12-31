"""Rebuild the small OULAD interaction table from the original OULAD CSVs."""
from __future__ import annotations

import argparse
import hashlib
import secrets
from pathlib import Path
from zipfile import ZipFile

import pandas as pd


def aggregate(source, destination: Path) -> None:
    parts = []
    for chunk in pd.read_csv(source, chunksize=400_000):
        chunk = chunk.dropna(subset=["id_student", "id_site", "date"])
        chunk["sum_click"] = pd.to_numeric(chunk["sum_click"], errors="coerce").fillna(0)
        chunk = chunk[chunk.sum_click > 0]
        parts.append(chunk.groupby(["id_student", "id_site"], as_index=False).agg(
            clicks=("sum_click", "sum"), last_day=("date", "max")))
    result = pd.concat(parts, ignore_index=True).groupby(["id_student", "id_site"], as_index=False).agg(
        clicks=("clicks", "sum"), last_day=("last_day", "max"))
    salt = secrets.token_bytes(32)
    result["user_key"] = result.id_student.astype(str).map(
        lambda value: hashlib.sha256(salt + value.encode("utf-8")).hexdigest()[:20])
    result.drop(columns="id_student").to_csv(destination, index=False)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    data_root = root / "data"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=None,
                        help="Dossier CSV ou archive ZIP OULAD. Sans argument, détection automatique dans data/.")
    args = parser.parse_args()
    if args.source is None:
        candidates = [data_root / "Oulad", data_root, data_root / "raw" / "anonymisedData.zip"]
        args.source = next((path for path in candidates if
                            ((path.is_dir() and (path / "studentVle.csv").exists() and (path / "vle.csv").exists())
                             or (path.is_file() and path.suffix.lower() == ".zip"))), None)
        if args.source is None:
            parser.error("Aucune source OULAD trouvée dans data/. Attendu : CSV dans data/ ou data/Oulad/, ou data/raw/anonymisedData.zip.")
    if args.source.is_dir() and not all((args.source / name).is_file() for name in ("studentVle.csv", "vle.csv")):
        parser.error(f"Le dossier source doit contenir studentVle.csv et vle.csv : {args.source}")
    out = data_root / "processed"
    out.mkdir(parents=True, exist_ok=True)
    if args.source.is_dir():
        aggregate(args.source / "studentVle.csv", out / "interactions.csv")
        pd.read_csv(args.source / "vle.csv").to_csv(out / "items.csv", index=False)
    else:
        with ZipFile(args.source) as archive:
            members = {Path(name).name: name for name in archive.namelist()}
            with archive.open(members["studentVle.csv"]) as stream:
                aggregate(stream, out / "interactions.csv")
            with archive.open(members["vle.csv"]) as stream:
                pd.read_csv(stream).to_csv(out / "items.csv", index=False)
    print(f"Fichiers prêts dans {out}")


if __name__ == "__main__":
    main()
