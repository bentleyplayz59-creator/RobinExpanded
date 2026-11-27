#!/usr/bin/env python3
"""Static checks for the RobinExpanded Content Patcher pack.

This validates pack structure and the first Grand Barn data contract only.
It does not replace an Android/SMAPI in-game test.
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "RobinExpanded"
errors = []

def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
        return None

manifest = load_json(PACK / "manifest.json")
content = load_json(PACK / "content.json")
i18n = load_json(PACK / "i18n" / "default.json")

if manifest:
    for key in ("Name", "Author", "Version", "UniqueID", "ContentPackFor"):
        if key not in manifest:
            errors.append(f"manifest.json: missing {key}")
    if manifest.get("UniqueID") != "BentleyPlayz.RobinExpanded":
        errors.append("manifest.json: unexpected UniqueID")
    if manifest.get("ContentPackFor", {}).get("UniqueID") != "Pathoschild.ContentPatcher":
        errors.append("manifest.json: missing Content Patcher dependency")

entry = None
if content:
    if content.get("Format") != "2.5.0":
        errors.append("content.json: expected Content Patcher format 2.5.0")
    for change in content.get("Changes", []):
        if change.get("Action") == "EditData" and change.get("Target") == "Data/Buildings":
            entry = change.get("Entries", {}).get("{{ModId}}_GrandBarn")
            if entry:
                break
    if entry is None:
        errors.append("content.json: Grand Barn Data/Buildings entry missing")

if entry:
    checks = {
        "BuildingToUpgrade": "Deluxe Barn",
        "IndoorMap": "Barn3",
        "IndoorMapType": "StardewValley.AnimalHouse",
        "MaxOccupants": 20,
        "HayCapacity": 600
    }
    for key, expected in checks.items():
        if entry.get(key) != expected:
            errors.append(f"Grand Barn: {key} must be {expected!r}")
    if "Barn" not in entry.get("ValidOccupantTypes", []):
        errors.append("Grand Barn: ValidOccupantTypes must include Barn")
    if entry.get("AllowAnimalPregnancy") is not True:
        errors.append("Grand Barn: animal pregnancy must be enabled")
    if entry.get("Size") != {"X": 9, "Y": 4}:
        errors.append("Grand Barn: placement footprint must be 9x4 tiles")
    if entry.get("AnimalDoor") != {"X": 6, "Y": 3, "Width": 2, "Height": 2}:
        errors.append("Grand Barn: AnimalDoor must be a 2x2 barn door")
    hopper = next((item for item in entry.get("IndoorItems", [])
                   if item.get("ItemId") == "(BC)99"), None)
    if not hopper:
        errors.append("Grand Barn: 1.6 Feed Hopper (BC)99 is missing")
    elif hopper.get("Tile") != {"X": 6, "Y": 3} or hopper.get("Indestructible") is not True:
        errors.append("Grand Barn: Feed Hopper must be indestructible at tile 6,3")

    for key in ("GrandBarn.Name", "GrandBarn.Description"):
        if not i18n or key not in i18n:
            errors.append(f"i18n/default.json: missing {key}")

sprite = PACK / "assets" / "buildings" / "GrandBarn.png"
if not sprite.is_file():
    errors.append("GrandBarn.png: missing")
else:
    data = sprite.read_bytes()
    if len(data) < 24 or data[:8] != bytes((137, 80, 78, 71, 13, 10, 26, 10)):
        errors.append("GrandBarn.png: invalid PNG")
    else:
        width, height = struct.unpack(">II", data[16:24])
        if (width, height) != (144, 128):
            errors.append(f"GrandBarn.png: expected 144x128 texture, got {width}x{height}")

if errors:
    print("VALIDATION FAILED")
    for error in errors:
        print(" -", error)
    sys.exit(1)

print("Static validation passed: Grand Barn data, 2x2 animal door, 1.6 feed hopper, sprite dimensions, and pack metadata.")
print("The 144x128 sprite sheet is separate from the 9x4 placement footprint.")
print("This is not an in-game test; verify upgrade, animal movement, feeding, and save/reload on Android.")
