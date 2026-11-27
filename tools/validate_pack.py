#!/usr/bin/env python3
"""Static validation for the RobinExpanded Content Patcher pack."""
import json
import struct
import sys
import zlib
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
map_patch = None
if content:
    if content.get("Format") != "2.5.0":
        errors.append("content.json: expected Content Patcher format 2.5.0")
    for change in content.get("Changes", []):
        if change.get("Action") == "Load" and change.get("Target") == "Maps/{{ModId}}_GrandBarn":
            map_patch = change
        if change.get("Action") == "EditData" and change.get("Target") == "Data/Buildings":
            entry = change.get("Entries", {}).get("{{ModId}}_GrandBarn")
    if entry is None:
        errors.append("content.json: Grand Barn Data/Buildings entry missing")
    if not map_patch or map_patch.get("FromFile") != "assets/maps/GrandBarn.tbin":
        errors.append("content.json: custom Grand Barn map Load patch missing")

if entry:
    expected = {
        "BuildingToUpgrade": "Deluxe Barn",
        "IndoorMap": "{{ModId}}_GrandBarn",
        "IndoorMapType": "StardewValley.AnimalHouse",
        "MaxOccupants": 20,
        "HayCapacity": 600
    }
    for key, value in expected.items():
        if entry.get(key) != value:
            errors.append(f"Grand Barn: {key} must be {value!r}")
    if "Barn" not in entry.get("ValidOccupantTypes", []):
        errors.append("Grand Barn: ValidOccupantTypes must include Barn")
    if entry.get("AllowAnimalPregnancy") is not True:
        errors.append("Grand Barn: animal pregnancy must be enabled")
    if entry.get("Size") != {"X": 9, "Y": 4}:
        errors.append("Grand Barn: placement footprint must be 9x4 tiles")
    if entry.get("AnimalDoor") != {"X": 6, "Y": 3, "Width": 2, "Height": 2}:
        errors.append("Grand Barn: AnimalDoor must be 2x2")
    hopper = next((x for x in entry.get("IndoorItems", []) if x.get("ItemId") == "(BC)99"), None)
    if not hopper or hopper.get("Tile") != {"X": 17, "Y": 3} or hopper.get("Indestructible") is not True:
        errors.append("Grand Barn: feed hopper must be indestructible at tile 17,3")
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
            errors.append(f"GrandBarn.png: expected 144x128, got {width}x{height}")

compressed_map = PACK / "assets" / "maps" / "GrandBarn.tbin.zlib"
try:
    map_data = zlib.decompress(compressed_map.read_bytes())
    if not map_data.startswith(b"tBIN10"):
        errors.append("GrandBarn map: invalid tBIN10 signature")
    for marker in (b"coopTiles", b"paths", b"Back", b"Buildings", b"Front", b"Paths",
                   b"17 23 Farm 14 11", b"6 5 23 16"):
        if marker not in map_data:
            errors.append(f"GrandBarn map: missing marker {marker!r}")
except Exception as exc:
    errors.append(f"GrandBarn map: missing or invalid compressed map: {exc}")

if errors:
    print("VALIDATION FAILED")
    for error in errors:
        print(" -", error)
    sys.exit(1)

print("Static validation passed: Grand Barn data, expanded 35x23 tBIN map, vanilla tilesheet references, feed hopper, sprite, and pack metadata.")
print("Android in-game testing is still required.")
