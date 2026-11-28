#!/usr/bin/env python3
"""Static validation for the integrated RobinExpanded SMAPI mod."""
import io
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


def read_tbin_map(data):
    if not data.startswith(b"tBIN10"):
        raise ValueError("invalid tBIN10 signature")
    stream = io.BytesIO(data[6:])
    def i32():
        raw = stream.read(4)
        if len(raw) != 4:
            raise ValueError("unexpected end of tBIN data")
        return struct.unpack("<i", raw)[0]
    def u8():
        raw = stream.read(1)
        if len(raw) != 1:
            raise ValueError("unexpected end of tBIN data")
        return raw[0]
    def string():
        length = i32()
        if length < 0 or length > 1000000:
            raise ValueError(f"invalid string length: {length}")
        raw = stream.read(length)
        if len(raw) != length:
            raise ValueError("unexpected end of tBIN string")
        return raw.decode("utf-8")
    def properties():
        result = {}
        for _ in range(i32()):
            key = string()
            kind = u8()
            if kind == 0:
                value = bool(u8())
            elif kind == 1:
                value = i32()
            elif kind == 2:
                raw = stream.read(4)
                if len(raw) != 4:
                    raise ValueError("unexpected end of tBIN float")
                value = struct.unpack("<f", raw)[0]
            elif kind == 3:
                value = string()
            else:
                raise ValueError(f"invalid tBIN property type: {kind}")
            result[key] = value
        return result
    def vec2():
        return (i32(), i32())
    map_id = string()
    description = string()
    map_properties = properties()
    sheets = {}
    for _ in range(i32()):
        sheet_id = string()
        _sheet_desc = string()
        image = string()
        sheet_size = vec2()
        tile_size = vec2()
        _margin = vec2()
        _spacing = vec2()
        _sheet_props = properties()
        sheets[sheet_id] = (image, sheet_size, tile_size)
    layers = {}
    for _ in range(i32()):
        layer_id = string()
        _visible = bool(u8())
        _layer_desc = string()
        size = vec2()
        _tile_size = vec2()
        _layer_props = properties()
        width, height = size
        rows = []
        current_sheet = ""
        for _y in range(height):
            row = []
            x = 0
            while x < width:
                tag = chr(u8())
                if tag == "N":
                    count = i32()
                    if count < 1 or x + count > width:
                        raise ValueError(f"invalid null run in {layer_id}")
                    row.extend([None] * count)
                    x += count
                elif tag == "T":
                    current_sheet = string()
                elif tag == "S":
                    index = i32()
                    blend = u8()
                    tile_props = properties()
                    row.append((current_sheet, index, blend, tile_props))
                    x += 1
                elif tag == "A":
                    _interval = i32()
                    frames = []
                    for _frame in range(i32()):
                        frame_tag = chr(u8())
                        if frame_tag == "T":
                            current_sheet = string()
                        elif frame_tag == "S":
                            frames.append((current_sheet, i32(), u8(), properties()))
                        else:
                            raise ValueError(f"invalid animated tile tag: {frame_tag}")
                    _animation_props = properties()
                    row.append(("ANIM", frames))
                    x += 1
                else:
                    raise ValueError(f"invalid tile tag: {tag}")
            rows.append(row)
        layers[layer_id] = {"size": size, "cells": rows}
    if stream.read(1):
        raise ValueError("unexpected trailing tBIN data")
    return map_id, map_properties, sheets, layers

manifest = load_json(PACK / "manifest.json")
content = load_json(PACK / "content.json")
i18n = load_json(PACK / "i18n" / "default.json")

if manifest:
    for key in ("Name", "Author", "Version", "UniqueID", "EntryDll", "MinimumApiVersion"):
        if key not in manifest:
            errors.append(f"manifest.json: missing {key}")
    if manifest.get("UniqueID") != "BentleyPlayz.RobinExpanded":
        errors.append("manifest.json: unexpected UniqueID")
    if manifest.get("EntryDll") != "RobinExpanded.dll":
        errors.append("manifest.json: EntryDll must be RobinExpanded.dll")
    if "ContentPackFor" in manifest:
        errors.append("manifest.json: integrated SMAPI mod must not declare ContentPackFor")
    if not (PACK / "RobinExpanded.csproj").is_file():
        errors.append("RobinExpanded.csproj: missing SMAPI code project")
    if not (PACK / "ModEntry.cs").is_file():
        errors.append("ModEntry.cs: missing integrated SMAPI entry point")

generated_buildings = load_json(PACK / "assets" / "data" / "buildings.json")
if generated_buildings:
    expected_ids = {"BentleyPlayz.RobinExpanded_GrandBarn", "BentleyPlayz.RobinExpanded_RoosthavenCoop", "BentleyPlayz.RobinExpanded_GreenhouseUpgrade"}
    if set(generated_buildings) != expected_ids:
        errors.append("assets/data/buildings.json: expected Grand Barn and Roosthaven Coop entries")
    for building_id, expected_upgrade, expected_type in [
        ("BentleyPlayz.RobinExpanded_GrandBarn", "Deluxe Barn", "Barn"),
        ("BentleyPlayz.RobinExpanded_RoosthavenCoop", "Deluxe Coop", "Coop"),
    ]:
        record = generated_buildings.get(building_id, {})
        if record.get("BuildingToUpgrade") != expected_upgrade:
            errors.append(f"{building_id}: incorrect BuildingToUpgrade")
        if expected_type not in record.get("ValidOccupantTypes", []):
            errors.append(f"{building_id}: missing ValidOccupantTypes entry {expected_type}")
else:
    errors.append("assets/data/buildings.json: generated typed building data is missing")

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
    if entry.get("AnimalDoor") != {"X": 6, "Y": 3, "Width": 2, "Height": 1}:
        errors.append("Grand Barn: AnimalDoor must be the unobstructed 2x1 vanilla-style hatch")
    if entry.get("SourceRect") != {"X": 0, "Y": 0, "Width": 144, "Height": 112}:
        errors.append("Grand Barn: SourceRect must exclude the 16px animal-door sprite strip")
    layers = entry.get("DrawLayers", [])
    expected_layers = [
        ({"X": 0, "Y": 112, "Width": 32, "Height": 16}, {"X": 96, "Y": 96}, {"X": 0, "Y": -19}),
        ({"X": 0, "Y": 112, "Width": 32, "Height": 12}, {"X": 96, "Y": 84}, {"X": 0, "Y": -19}),
        ({"X": 32, "Y": 112, "Width": 32, "Height": 16}, {"X": 96, "Y": 80}, {"X": 0, "Y": 0}),
        ({"X": 64, "Y": 112, "Width": 32, "Height": 16}, {"X": 96, "Y": 96}, {"X": 0, "Y": 0}),
    ]
    if len(layers) != len(expected_layers):
        errors.append("Grand Barn: expected four vertical animal-door draw layers")
    else:
        for index, (source_rect, draw_position, offset) in enumerate(expected_layers):
            layer = layers[index]
            if layer.get("SourceRect") != source_rect or layer.get("DrawPosition") != draw_position or layer.get("AnimalDoorOffset") != offset:
                errors.append(f"Grand Barn: animal-door draw layer {index + 1} does not match the vanilla vertical hatch layout")
    hopper = next((x for x in entry.get("IndoorItems", []) if x.get("ItemId") == "(BC)99"), None)
    if not hopper or hopper.get("Tile") != {"X": 8, "Y": 7} or hopper.get("Indestructible") is not True:
        errors.append("Grand Barn: feed hopper must be indestructible at accessible floor tile 10,18")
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

    map_id, map_props, sheets, layers = read_tbin_map(map_data)
    if map_id != "GrandBarn":
        errors.append(f"GrandBarn map: expected ID GrandBarn, got {map_id!r}")
    if map_props.get("Warp") != "17 23 Farm 14 11":
        errors.append("GrandBarn map: warp must lead from 17,23 to Farm 14,11")
    if map_props.get("ProduceArea") != "6 5 23 16":
        errors.append("GrandBarn map: ProduceArea must be 6 5 23 16")
    expected_sheets = {
        "barn": ("coopTiles", (4, 19), (16, 16)),
        "p": ("paths", (4, 6), (16, 16)),
    }
    for sheet_id, expected in expected_sheets.items():
        if sheets.get(sheet_id) != expected:
            errors.append(f"GrandBarn map: unexpected tilesheet metadata for {sheet_id!r}")
    if set(layers) != {"Back", "Buildings", "Front", "Paths"}:
        errors.append("GrandBarn map: expected Back, Buildings, Front, and Paths layers")
    for layer_id, layer in layers.items():
        if layer["size"] != (35, 23):
            errors.append(f"GrandBarn map: {layer_id} layer must be 35x23")
        for y, row in enumerate(layer["cells"]):
            for x, tile in enumerate(row):
                if tile is None or tile[0] == "ANIM":
                    continue
                sheet_id, index = tile[0], tile[1]
                if sheet_id not in sheets:
                    errors.append(f"GrandBarn map: unknown tilesheet {sheet_id!r} at {layer_id} {x},{y}")
                elif index < 0 or index >= sheets[sheet_id][1][0] * sheets[sheet_id][1][1]:
                    errors.append(f"GrandBarn map: invalid tile index {index} at {layer_id} {x},{y}")
    buildings = layers.get("Buildings", {}).get("cells", [])
    front = layers.get("Front", {}).get("cells", [])
    paths = layers.get("Paths", {}).get("cells", [])
    if len(buildings) > 22 and len(front) > 22 and len(paths) > 22:
        expected_buildings = {16: ("barn", 4), 17: None, 18: ("barn", 6)}
        expected_front = {16: ("barn", 8), 17: ("barn", 9), 18: ("barn", 10)}
        for x, expected in expected_buildings.items():
            actual = buildings[22][x]
            actual = None if actual is None else actual[:2]
            if actual != expected:
                errors.append(f"GrandBarn map: doorway Buildings tile at {x},22 must be {expected!r}")
        for x, expected in expected_front.items():
            actual = front[22][x]
            actual = None if actual is None else actual[:2]
            if actual != expected:
                errors.append(f"GrandBarn map: doorway Front tile at {x},22 must be {expected!r}")
        path_tile = paths[22][17]
        if path_tile is None or path_tile[:2] != ("p", 8):
            errors.append("GrandBarn map: exit threshold path tile must be p:8 at 17,22")
    else:
        errors.append("GrandBarn map: doorway layers are missing required rows")
except Exception as exc:
    errors.append(f"GrandBarn map: missing or invalid compressed map: {exc}")


# Roosthaven Coop: validate the Content Patcher Vector2 shape and vanilla coop behavior.
coop_entry = None
coop_map_patch = None
coop_sprite_patch = None
if content:
    for change in content.get("Changes", []):
        if change.get("Action") == "Load":
            if change.get("Target") == "Maps/{{ModId}}_RoosthavenCoop":
                coop_map_patch = change
            if change.get("Target") == "Mods/{{ModId}}/RoosthavenCoop":
                coop_sprite_patch = change
        if change.get("Action") == "EditData" and change.get("Target") == "Data/Buildings":
            coop_entry = change.get("Entries", {}).get("{{ModId}}_RoosthavenCoop")
    if not coop_map_patch or coop_map_patch.get("FromFile") != "assets/maps/RoosthavenCoop.tbin":
        errors.append("content.json: Roosthaven Coop map Load patch missing")
    if not coop_sprite_patch or coop_sprite_patch.get("FromFile") != "assets/buildings/RoosthavenCoop.png":
        errors.append("content.json: Roosthaven Coop exterior Load patch missing")

def vector_object(value):
    return isinstance(value, dict) and set(value) == {"X", "Y"} and all(isinstance(value[k], (int, float)) for k in ("X", "Y"))

def normalize_vanilla_vectors(value, key=None):
    vector_keys = {"Size", "HumanDoor", "Tile", "Source", "Destination", "DrawPosition", "AnimalDoorOffset"}
    if isinstance(value, dict):
        return {k: normalize_vanilla_vectors(v, k) for k, v in value.items()}
    if isinstance(value, list):
        if key in vector_keys and len(value) == 2 and all(isinstance(v, (int, float)) for v in value):
            return {"X": value[0], "Y": value[1]}
        return [normalize_vanilla_vectors(v) for v in value]
    return value

if coop_entry:
    expected = {
        "BuildingToUpgrade": "Deluxe Coop",
        "IndoorMap": "{{ModId}}_RoosthavenCoop",
        "IndoorMapType": "StardewValley.AnimalHouse",
        "MaxOccupants": 20,
        "Size": {"X": 9, "Y": 4},
        "ValidOccupantTypes": ["Coop"],
        "AllowAnimalPregnancy": False,
        "HumanDoor": {"X": 2, "Y": 3},
        "AnimalDoor": {"X": 3, "Y": 3, "Width": 2, "Height": 1},
        "SourceRect": {"X": 0, "Y": 0, "Width": 144, "Height": 112},
        "HayCapacity": 0,
    }
    for key, value in expected.items():
        if coop_entry.get(key) != value:
            errors.append(f"Roosthaven Coop: {key} must be {value!r}")

    vector_fields = {
        "UpgradeSignTile": {"X": 4, "Y": 2},
        "Size": {"X": 9, "Y": 4},
        "SeasonOffset": {"X": 0, "Y": 0},
        "DrawOffset": {"X": 0, "Y": 0},
        "BuildMenuDrawOffset": {"X": 0, "Y": 0},
        "HumanDoor": {"X": 2, "Y": 3},
    }
    for key, value in vector_fields.items():
        if coop_entry.get(key) != value or not vector_object(coop_entry.get(key)):
            errors.append(f"Roosthaven Coop: {key} must use the Vector2 object form {value!r}")

    # Exterior interaction geometry must align with the bottom row of the
    # 9x4 footprint. The artwork's door pixels are drawn at tile-row Y=3.
    footprint = coop_entry.get("Size", {})
    bottom_row = footprint.get("Y", 0) - 1
    if coop_entry.get("HumanDoor", {}).get("Y") != bottom_row:
        errors.append(f"Roosthaven Coop: HumanDoor must be on bottom footprint row {bottom_row}")
    if coop_entry.get("AnimalDoor", {}).get("Y") != bottom_row:
        errors.append(f"Roosthaven Coop: AnimalDoor must be on bottom footprint row {bottom_row}")

    expected_collision = "\n".join(["X" * footprint.get("X", 0)] * footprint.get("Y", 0))
    if coop_entry.get("CollisionMap") != expected_collision:
        errors.append("Roosthaven Coop: CollisionMap must block the entire footprint; no walkable doorway cells")

    for layer in coop_entry.get("DrawLayers", []):
        draw_position = layer.get("DrawPosition", {})
        if draw_position.get("Y") != bottom_row * 32:
            errors.append(f"Roosthaven Coop: draw layer {layer.get('Id')} must align to bottom footprint row {bottom_row} (pixel Y={bottom_row * 32})")

    items = coop_entry.get("IndoorItems", [])
    hopper = next((x for x in items if x.get("ItemId") == "(BC)99"), None)
    incubator = next((x for x in items if x.get("ItemId") == "(BC)101"), None)
    if not hopper or hopper.get("Tile") != {"X": 3, "Y": 3} or hopper.get("Indestructible") is not True:
        errors.append("Roosthaven Coop: vanilla feed hopper must be indestructible at (3,3)")
    if not incubator or incubator.get("Tile") != {"X": 2, "Y": 3} or incubator.get("Indestructible") is not True:
        errors.append("Roosthaven Coop: vanilla incubator must be indestructible at (2,3)")
    for item in items:
        if not vector_object(item.get("Tile")):
            errors.append(f"Roosthaven Coop: IndoorItems tile for {item.get('Id')} must use Vector2 object form")

    if coop_entry.get("AddMailOnBuild") != ["incubator"]:
        errors.append("Roosthaven Coop: incubator unlock mail wasn't preserved")
    expected_moves = [
        {"Id": "Default_KeepAlongWall_Top", "Source": {"X": 14, "Y": 4}, "Destination": {"X": 20, "Y": 4}, "Size": {"X": 1, "Y": 1}, "UnlessItemId": None},
        {"Id": "Default_KeepAlongWall_Middle", "Source": {"X": 14, "Y": 7}, "Destination": {"X": 21, "Y": 7}, "Size": {"X": 1, "Y": 1}, "UnlessItemId": None},
        {"Id": "Default_KeepAlongWall_Bottom", "Source": {"X": 14, "Y": 8}, "Destination": {"X": 21, "Y": 8}, "Size": {"X": 1, "Y": 1}, "UnlessItemId": None},
    ]
    if coop_entry.get("IndoorItemMoves") != expected_moves:
        errors.append("Roosthaven Coop: Deluxe Coop fixture relocation vectors must use Vector2 objects and retain vanilla positions")

    expected_layers = [
        ({"X": 0, "Y": 112, "Width": 32, "Height": 16}, {"X": 48, "Y": 96}, {"X": 0, "Y": -13}),
        ({"X": 32, "Y": 112, "Width": 32, "Height": 16}, {"X": 48, "Y": 96}, {"X": 0, "Y": 0}),
    ]
    layers = coop_entry.get("DrawLayers", [])
    if len(layers) != len(expected_layers):
        errors.append("Roosthaven Coop: expected closed/open animal-door draw layers")
    else:
        for index, (source_rect, draw_position, offset) in enumerate(expected_layers):
            layer = layers[index]
            if layer.get("SourceRect") != source_rect or layer.get("DrawPosition") != draw_position or layer.get("AnimalDoorOffset") != offset:
                errors.append(f"Roosthaven Coop: animal-door draw layer {index + 1} is incorrect")
            if not vector_object(layer.get("DrawPosition")) or not vector_object(layer.get("AnimalDoorOffset")):
                errors.append(f"Roosthaven Coop: draw-layer vectors {index + 1} must use Vector2 object form")

    action_tiles = coop_entry.get("ActionTiles", [])
    door_actions = [x for x in action_tiles if x.get("Action") == "BuildingToggleAnimalDoor"]
    expected_action_tiles = [{"X": 3, "Y": 3}, {"X": 4, "Y": 3}]
    actual_action_tiles = [x.get("Tile") for x in door_actions]
    if actual_action_tiles != expected_action_tiles:
        errors.append(f"Roosthaven Coop: animal-door toggle action tiles must be {expected_action_tiles!r}")
    for action in door_actions:
        if not vector_object(action.get("Tile")):
            errors.append("Roosthaven Coop: animal-door toggle action tiles must use Vector2 object form")

    vanilla_refs = load_json(ROOT / "References" / "Buildings.json")
    deluxe_ref = vanilla_refs.get("Deluxe Coop", {}) if vanilla_refs else {}
    if normalize_vanilla_vectors(coop_entry.get("IndoorItems")) != normalize_vanilla_vectors(deluxe_ref.get("IndoorItems")):
        errors.append("Roosthaven Coop: vanilla Deluxe Coop indoor items differ from reference")
    if normalize_vanilla_vectors(coop_entry.get("IndoorItemMoves")) != normalize_vanilla_vectors(deluxe_ref.get("IndoorItemMoves")):
        errors.append("Roosthaven Coop: vanilla Deluxe Coop fixture moves differ from reference")
coop_sprite=PACK/"assets"/"buildings"/"RoosthavenCoop.png"
if not coop_sprite.is_file(): errors.append("RoosthavenCoop.png: missing")
else:
    data=coop_sprite.read_bytes()
    if len(data)<24 or data[:8]!=bytes((137,80,78,71,13,10,26,10)): errors.append("RoosthavenCoop.png: invalid PNG")
    else:
        width,height=struct.unpack(">II",data[16:24])
        if (width,height)!=(144,128): errors.append(f"RoosthavenCoop.png: expected 144x128, got {width}x{height}")
try:
    coop_data=zlib.decompress((PACK/"assets"/"maps"/"RoosthavenCoop.tbin.zlib").read_bytes())
    coop_id,coop_props,coop_sheets,coop_layers=read_tbin_map(coop_data)
    if coop_id!="RoosthavenCoop": errors.append("Roosthaven Coop map: incorrect map ID")
    if coop_props.get("Warp")!="2 23 Farm 21 11": errors.append("Roosthaven Coop map: bottom-left exit warp must align with exterior HumanDoor (2,3)")
    if coop_props.get("ProduceArea")!="2 4 19 18": errors.append("Roosthaven Coop map: expanded produce area missing")
    if set(coop_layers)!={"Back","Buildings","Front","Paths"}: errors.append("Roosthaven Coop map: expected four vanilla layers")
    for lid,layer in coop_layers.items():
        if layer["size"]!=(23,23): errors.append(f"Roosthaven Coop map: {lid} layer must be 23x23")
    for sid,expected in {"Coop":("coopTiles",(4,19),(16,16)),"p":("paths",(4,6),(16,16))}.items():
        if coop_sheets.get(sid)!=expected: errors.append(f"Roosthaven Coop map: incorrect vanilla tilesheet {sid}")
    back_cells=coop_layers.get("Back",{}).get("cells",[])
    if len(back_cells)==23:
        for y,row in enumerate(back_cells):
            missing_floor=[x for x in range(1,22) if row[x] is None]
            if missing_floor:
                errors.append(f"Roosthaven Coop map: floor has a gap on Back row {y}, column(s) {missing_floor}")
                break
        if any(back_cells[y][8] is not None and back_cells[y][8][0]=="Coop" and back_cells[y][8][1]==21 for y in range(9,22)):
            errors.append("Roosthaven Coop map: stray repeated decorative tile remains in the lower floor")
    for y in range(6,23):
        for lid in ("Buildings","Front"):
            row=coop_layers[lid]["cells"][y]
            if row[0] is None or row[22] is None:
                errors.append(f"Roosthaven Coop map: {lid} side wall missing at row {y}")
                break
    if all(name in coop_layers for name in ("Back","Buildings","Front","Paths")):
        source_map=read_tbin_map((ROOT/"References"/"Coop3.tbin").read_bytes())
        source_layers=source_map[3]
        # The original vanilla bottom wall is retained, shifted down by 13 rows.
        if coop_layers["Front"]["cells"][21] != source_layers["Front"]["cells"][8]:
            errors.append("Roosthaven Coop map: vanilla Front bottom-wall edge must be preserved at row 21")
        if coop_layers["Front"]["cells"][22] != source_layers["Front"]["cells"][9]:
            errors.append("Roosthaven Coop map: vanilla Front bottom wall/door notch must be preserved at row 22")
        if coop_layers["Buildings"]["cells"][22] != source_layers["Buildings"]["cells"][9]:
            errors.append("Roosthaven Coop map: vanilla Buildings bottom wall/door notch must be preserved at row 22")
        # Preserve the vanilla doorway geometry by comparing the full
        # Buildings/Front rows against the original Coop3 source above; the
        # Front layer can legitimately contain an overlay tile at x=2.
        threshold=coop_layers["Paths"]["cells"][22][2]
        if not threshold or threshold[0]!="p" or threshold[1]!=8:
            errors.append("Roosthaven Coop map: vanilla doorway threshold must remain at Paths (2,22)")
        # The old wall edge must not remain across the middle after row insertion.
        front_cells=coop_layers["Front"]["cells"]
        for y in range(6,19):
            stray=[x for x in range(1,22) if front_cells[y][x] is not None]
            if stray:
                errors.append(f"Roosthaven Coop map: unexpected interior Front wall tiles at row {y}, columns {stray}")
                break
        # Real vanilla hay artwork only (tile 54 is a plain plank-seam tile).
        hay_tiles={13,14,15,17,18,19,21,22,23}
        hay_count=sum(1 for y in range(5,22) for tile in back_cells[y][1:22] if tile is not None and tile[0]=="Coop" and tile[1] in hay_tiles)
        scattered=sum(1 for y in range(9,21) for tile in back_cells[y][1:22] if tile is not None and tile[0]=="Coop" and tile[1] in hay_tiles)
        if hay_count < 60 or scattered < 25:
            errors.append(f"Roosthaven Coop map: too little scattered hay (total {hay_count}, mid-room {scattered})")
        # Only the original vanilla doorway barrier tiles may remain at x=2.
        barriers=[]
        for y,row in enumerate(back_cells):
            tile=row[2]
            if tile is not None and tile[3].get("NPCBarrier"):
                barriers.append((2,y))
        if barriers != [(2,21),(2,22)]:
            errors.append(f"Roosthaven Coop map: NPCBarrier tiles must remain only at vanilla doorway positions [(2,21),(2,22)], got {barriers}")
        # The right wood-stack cap remains at the top; its shifted duplicate is cleared.
        buildings_cells=coop_layers["Buildings"]["cells"]
        if buildings_cells[6][21] is None:
            errors.append("Roosthaven Coop map: right wood-stack cap missing at Buildings (21,6)")
        if buildings_cells[19][21] is not None:
            errors.append("Roosthaven Coop map: displaced right wood-stack tile remains at Buildings (21,19)")
except Exception as exc:
    errors.append(f"Roosthaven Coop map: missing or invalid expanded tBIN: {exc}")
meta=load_json(ROOT/"References"/"Coop3.json")
if not meta or meta.get("header",{}).get("formatVersion")!=5 or meta.get("content",{}).get("export")!="Coop3.tbin": errors.append("References/Coop3.json: source export metadata missing")
try:
    source=read_tbin_map((ROOT/"References"/"Coop3.tbin").read_bytes())
    if source[0]!="Coop" or source[3].get("Back",{}).get("size")!=(23,10): errors.append("References/Coop3.tbin: original 23x10 source map wasn't preserved")
except Exception as exc: errors.append(f"References/Coop3.tbin: invalid source reference: {exc}")

if errors:
    print("VALIDATION FAILED")
    for error in errors:
        print(" -", error)
        print(f"::error::{error}", flush=True)
    sys.exit(1)

print("Static validation passed: integrated SMAPI mod manifest/source, building data, maps, vanilla references, exterior sprites, animal doors, incubator, and feed hopper.")
print("Android in-game testing is still required.")
