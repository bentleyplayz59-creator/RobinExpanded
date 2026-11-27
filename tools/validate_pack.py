#!/usr/bin/env python3
"""Static checks for the RobinExpanded Content Patcher pack.

This validates structure only. It does NOT prove the pack works in Stardew
Valley / SMAPI; that needs in-game testing.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent / "RobinExpanded"
errors = []


def load_json(path):
    text = path.read_text(encoding="utf-8-sig")
    # SMAPI/Content Patcher allow // and /* */ comments and trailing commas.
    text = re.sub(r'(?m)^\s*//.*$', '', text)
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    text = re.sub(r',(\s*[}\]])', r'\1', text)
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        errors.append(f"{path.name}: invalid JSON: {e}")
        return None


manifest = load_json(PACK / "manifest.json")
content = load_json(PACK / "content.json")
i18n = load_json(PACK / "i18n" / "default.json")

if manifest:
    for key in ("Name", "Author", "Version", "UniqueID", "ContentPackFor"):
        if key not in manifest:
            errors.append(f"manifest.json: missing {key}")
    if content and "ContentPackFor" in manifest:
        fmt = tuple(int(p) for p in str(content.get("Format", "0")).split("."))
        mv = tuple(int(p) for p in manifest["ContentPackFor"].get("MinimumVersion", "0").split("."))
        if mv < fmt:
            errors.append(f"manifest MinimumVersion {mv} is older than content.json Format {fmt}")

if content:
    changes = content.get("Changes", [])
    if not changes:
        errors.append("content.json: no Changes")
    for c in changes:
        name = c.get("LogName", c.get("Action"))
        ff = c.get("FromFile")
        if ff and "{{" not in ff and not (PACK / ff).exists():
            errors.append(f"content.json [{name}]: FromFile missing: {ff}")
        if ff and ff.lower().endswith(".tmx"):
            try:
                ET.parse(PACK / ff)
            except Exception as e:
                errors.append(f"{ff}: not valid XML: {e}")
        if i18n:
            blob = json.dumps(c)
            for key in re.findall(r"\{\{i18n:\s*([^}\s]+)\s*\}\}", blob):
                if key not in i18n:
                    errors.append(f"content.json [{name}]: i18n key missing: {key}")

# Map validation (if a .tmx is present).
for tmx in PACK.rglob("*.tmx"):
    try:
        root = ET.parse(tmx).getroot()
    except Exception as e:
        errors.append(f"{tmx.name}: {e}")
        continue
    w, h = int(root.get("width")), int(root.get("height"))
    layers = {l.get("name"): l for l in root.findall("layer")}
    for need in ("Back", "Buildings", "Front"):
        if need not in layers:
            errors.append(f"{tmx.name}: missing layer {need}")
    for name, l in layers.items():
        data = l.find("data")
        if data is None or data.get("encoding") != "csv":
            errors.append(f"{tmx.name}: layer {name} must use CSV encoding")
            continue
        vals = [v for v in re.split(r"[\s,]+", data.text.strip()) if v]
        if len(vals) != w * h:
            errors.append(f"{tmx.name}: layer {name} has {len(vals)} tiles, expected {w*h}")
    props = {p.get("name"): p.get("value") for p in root.findall("./properties/property")}
    print(f"{tmx.name}: {w}x{h} tiles, layers={list(layers)}, properties={sorted(props)}")

if errors:
    print("VALIDATION FAILED")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("Static validation passed (structure only; not an in-game test).")
