"""Randomly assign 20–30 consented opaque participant codes to A/B arms."""
from __future__ import annotations

import argparse
import csv
import re
import secrets
from pathlib import Path


CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,40}$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codes", type=Path, required=True,
                        help="UTF-8 text file: one random opaque code per consented participant, no names/IDs.")
    parser.add_argument("--output", type=Path, default=Path("data/field/arm_assignment.csv"))
    args = parser.parse_args()
    codes = [line.strip() for line in args.codes.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not 20 <= len(codes) <= 30:
        parser.error(f"Il faut 20–30 codes de participants consentants; reçu : {len(codes)}")
    if len(set(codes)) != len(codes):
        parser.error("Les codes doivent être uniques.")
    if any(not CODE_PATTERN.fullmatch(code) for code in codes):
        parser.error("Format code invalide : 8–40 caractères alphanumériques, tiret ou underscore.")
    randomizer = secrets.SystemRandom()
    randomizer.shuffle(codes)
    arms = ["A" if i % 2 == 0 else "B" for i in range(len(codes))]
    randomizer.shuffle(arms)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["participant_code", "arm"])
        writer.writerows(zip(codes, arms))
    print(f"Attribution A/B équilibrée créée pour {len(codes)} codes; aucun nom ni identifiant source.")
    print(f"Fichier local à protéger : {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
