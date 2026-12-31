"""Validate a real, consented TN/TA interaction CSV and emit only aggregates."""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    "participant_code", "arm", "event_time_utc", "module", "item_id", "event_type", "consent"
}
DIRECT_IDENTIFIERS = {
    "name", "first_name", "last_name", "email", "phone", "student_id", "id_student",
    "student_number", "address", "birth_date",
}
EVENTS = {"recommendation_shown", "opened", "useful", "not_useful"}
CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,40}$")


def validate(path: Path) -> dict:
    if not path.is_file():
        raise ValueError(f"Fichier absent : {path}. Aucune interaction terrain n’est fournie.")
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = set(reader.fieldnames or [])
        missing = REQUIRED - fields
        direct = fields & DIRECT_IDENTIFIERS
        if missing:
            raise ValueError(f"Colonnes manquantes : {', '.join(sorted(missing))}")
        if direct:
            raise ValueError(f"Colonnes identifiantes interdites : {', '.join(sorted(direct))}")

        rows = list(reader)

    errors: list[str] = []
    participants: set[str] = set()
    arms: dict[str, set[str]] = defaultdict(set)
    event_counts: Counter[tuple[str, str]] = Counter()
    module_counts: Counter[str] = Counter()
    seen_events: Counter[tuple[str, str, str]] = Counter()
    for line, row in enumerate(rows, start=2):
        code = (row.get("participant_code") or "").strip()
        arm = (row.get("arm") or "").strip().upper()
        event = (row.get("event_type") or "").strip()
        consent = (row.get("consent") or "").strip().lower()
        if not CODE_PATTERN.fullmatch(code):
            errors.append(f"Ligne {line}: code participant manquant ou format invalide")
        else:
            participants.add(code)
        if arm not in {"A", "B"}:
            errors.append(f"Ligne {line}: bras attendu A ou B")
        elif code:
            arms[code].add(arm)
        if event not in EVENTS:
            errors.append(f"Ligne {line}: type d’événement invalide")
        if consent not in {"yes", "oui"}:
            errors.append(f"Ligne {line}: consentement explicite absent")
        try:
            stamp = datetime.fromisoformat((row.get("event_time_utc") or "").replace("Z", "+00:00"))
            if stamp.utcoffset() is None:
                raise ValueError
        except ValueError:
            errors.append(f"Ligne {line}: date UTC ISO 8601 invalide")
        module = (row.get("module") or "").strip()
        item = (row.get("item_id") or "").strip()
        if not module or not item:
            errors.append(f"Ligne {line}: module et item_id sont obligatoires")
        if arm in {"A", "B"} and event in EVENTS:
            event_counts[(arm, event)] += 1
            module_counts[module] += 1
            if code:
                seen_events[(code, arm, event)] += 1

    if not 20 <= len(participants) <= 30:
        errors.append(f"Effectif hors cible : {len(participants)} codes distincts (attendu 20–30)")
    if not 150 <= len(rows) <= 250:
        errors.append(f"Volume hors cible : {len(rows)} lignes (attendu 150–250)")
    if not arms.get("A") or not arms.get("B"):
        errors.append("Les deux bras A et B doivent être représentés")
    if any(len(arms[code]) != 1 for code in participants):
        errors.append("Un participant apparaît dans plusieurs bras; garder une attribution stable")
    if errors:
        raise ValueError("Validation refusée :\n- " + "\n- ".join(errors[:30]))

    def arm_summary(arm: str) -> dict[str, float | int]:
        shown = event_counts[(arm, "recommendation_shown")]
        opened = event_counts[(arm, "opened")]
        useful = event_counts[(arm, "useful")]
        return {
            "participants": len(arms[arm]),
            "events": sum(count for (which, _), count in event_counts.items() if which == arm),
            "recommendations_shown": shown,
            "opened": opened,
            "useful_feedback": useful,
            "not_useful_feedback": event_counts[(arm, "not_useful")],
            "open_rate": round(opened / shown, 5) if shown else 0.0,
            "useful_per_open": round(useful / opened, 5) if opened else 0.0,
        }

    return {
        "status": "validated_real_consenting_field_data",
        "participants": len(participants),
        "interactions": len(rows),
        "arms": {arm: arm_summary(arm) for arm in ("A", "B")},
        "modules": dict(sorted(module_counts.items())),
        "participant_codes_exported": False,
        "note": "Résumé agrégé descriptif; validation de données ne prouve pas la représentativité ni un effet causal.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "field" / "interactions.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "generated" / "terrain_summary.json")
    args = parser.parse_args()
    try:
        result = validate(args.input)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Résumé agrégé écrit dans : {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
