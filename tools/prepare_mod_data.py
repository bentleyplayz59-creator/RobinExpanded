#!/usr/bin/env python3
"""Generate the typed building-data asset used by the integrated SMAPI mod."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "RobinExpanded"
MOD_ID = "BentleyPlayz.RobinExpanded"
CONTENT = PACK / "content.json"
OUTPUT = PACK / "assets" / "data" / "buildings.json"


def replace_tokens(value):
    if isinstance(value, str):
        return value.replace("{{ModId}}", MOD_ID)
    if isinstance(value, list):
        return [replace_tokens(item) for item in value]
    if isinstance(value, dict):
        return {replace_tokens(key): replace_tokens(item) for key, item in value.items()}
    return value


def main():
    definition = json.loads(CONTENT.read_text(encoding="utf-8"))
    entries = {}
    for change in definition.get("Changes", []):
        if change.get("Action") == "EditData" and change.get("Target") == "Data/Buildings":
            entries.update(replace_tokens(change.get("Entries", {})))

    expected = {
        MOD_ID + "_GrandBarn",
        MOD_ID + "_RoosthavenCoop",
        MOD_ID + "_GreenhouseUpgrade",
    }
    if set(entries) != expected:
        raise SystemExit(f"Expected exactly {sorted(expected)}, found {sorted(entries)}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated {OUTPUT.relative_to(ROOT)} with {len(entries)} building entries.")


if __name__ == "__main__":
    main()
