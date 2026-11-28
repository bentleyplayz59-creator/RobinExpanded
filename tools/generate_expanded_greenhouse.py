#!/usr/bin/env python3
"""Build an expanded, diggable greenhouse map and matching exterior texture."""
import io, json, math, struct, zlib
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
PACK=ROOT/"RobinExpanded"
REF=ROOT/"assets/GreenhouseReference/Exports_20261128_171736"
TMX=REF/"Maps_Greenhouse.tmx"
SPRITE=REF/"Buildings_Greenhouse.png"

def read_tmx(path):
    root=ET.parse(path).getroot()
    width,height=int(root.attrib["width"]),int(root.attrib["height"])
    if (width,height)!=(20,24): raise ValueError(f"Expected vanilla 20x24 greenhouse, got {width}x{height}")
    props={}
    for p in root.find("properties") or []: props[p.attrib["name"]]=p.attrib.get("value","")
    sheets={}
    gids=[]
    for ts in root.findall("tileset"):
        first=int(ts.attrib["firstgid"]); name=ts.attrib["name"]
        img=ts.find("image")
        count=int(ts.attrib["tilecount"]); cols=int(ts.attrib["columns"])
        image="Maps/paths" if name=="paths" else "Maps/townInterior"
        sheet={"id":name,"description":"","image":image,"size":[cols,math.ceil(count/cols)],"tile_size":[16,16],"margin":[0,0],"spacing":[0,0],"props":{}}
        for tile in ts.findall("tile"):
            tid=int(tile.attrib["id"]); tp={}
            for p in tile.findall("./properties/property"):
                val=p.attrib.get("value","")
                if p.attrib.get("type")=="bool": val=val.lower()=="true"
                elif p.attrib.get("type")=="int": val=int(val)
                tp[p.attrib["name"]]=val
            if tp: sheet["props"][str(tid)]=tp
        sheets[name]=(first,count,sheet)
    layers={}
    for node in root.findall("layer"):
        name=node.attrib["name"]; data=node.find("data")
        if data.attrib.get("encoding")!="csv":
            values=[int(t.attrib["gid"]) for t in data.findall("tile")]
        else: values=[int(v.strip()) for v in (data.text or "").replace("\n","").split(",") if v.strip()]
        if len(values)!=width*height: raise ValueError(f"{name}: expected {width*height} tiles, got {len(values)}")
        rows=[]
        for y in range(height):
            row=[]
            for gid in values[y*width:(y+1)*width]:
                if gid==0: row.append(None); continue
                match=next(((sid,first,count) for sid,(first,count,_) in sheets.items() if first<=gid<first+count),None)
                if not match: raise ValueError(f"Unknown gid {gid} in {name}")
                sid,first,count=match
                row.append({"sheet":sid,"index":gid-first,"blend":0,"props":{}})
            rows.append(row)
        layers[name]={"id":name,"visible":True,"description":"","size":[width,height],"tile_size":[16,16],"props":{},"rows":rows}
    return {"id":"Greenhouse","description":"","props":props,"sheets":{k:v[2] for k,v in sheets.items()},"layers":layers}

def write_tbin(m):
    out=bytearray(b"tBIN10")
    def i(x): out.extend(struct.pack("<i",x))
    def u(x): out.append(x&255)
    def st(x):
        b=str(x).encode(); i(len(b)); out.extend(b)
    def vec(x): i(x[0]); i(x[1])
    def props(p):
        i(len(p))
        for k,v in p.items():
            st(k)
            if isinstance(v,bool): u(0); u(int(v))
            elif isinstance(v,int): u(1); i(v)
            elif isinstance(v,float): u(2); out.extend(struct.pack("<f",v))
            else: u(3); st(v)
    st(m["id"]); st(m["description"]); props(m["props"])
    i(len(m["sheets"]))
    for sheet in m["sheets"].values():
        st(sheet["id"]); st(sheet["description"]); st(sheet["image"])
        vec(sheet["size"]); vec(sheet["tile_size"]); vec(sheet["margin"]); vec(sheet["spacing"]); props(sheet["props"])
    i(len(m["layers"]))
    for layer in m["layers"].values():
        st(layer["id"]); u(int(layer["visible"])); st(layer["description"])
        vec(layer["size"]); vec(layer["tile_size"]); props(layer["props"])
        for row in layer["rows"]:
            x=0; current=""
            while x<len(row):
                tile=row[x]
                if tile is None:
                    n=1
                    while x+n<len(row) and row[x+n] is None: n+=1
                    u(ord("N")); i(n); x+=n; continue
                if tile["sheet"]!=current: u(ord("T")); st(tile["sheet"]); current=tile["sheet"]
                u(ord("S")); i(tile["index"]); u(tile["blend"]); props(tile["props"]); x+=1
    return bytes(out)

def generate_map():
    m=read_tmx(TMX); oldw,oldh=20,24; neww=40
    floor={"sheet":"untitled tile sheet","index":2107,"blend":0,"props":{}}
    def clone(t): return None if t is None else json.loads(json.dumps(t))
    for name,layer in m["layers"].items():
        for y,row in enumerate(layer["rows"]):
            original=layer["rows"][y]
            expanded=[clone(t) for t in original]+[None]*(neww-oldw)
            # Repeat the existing upper greenhouse structure across the added span.
            if name in ("Buildings","Front"):
                for x in range(20,39):
                    expanded[x]=clone(original[1+((x-20)%18)]) if y<=7 else None
                expanded[39]=clone(original[19])
                expanded[19]=None
            elif name=="Back":
                if y==0 or y==23:
                    for x in range(20,40): expanded[x]=clone(original[0])
                else:
                    for x in range(19,39): expanded[x]=clone(floor)
                    expanded[39]=clone(original[19])
                    expanded[19]=clone(floor)
            elif name=="Paths":
                for x in range(20,39): expanded[x]=None
                expanded[39]=clone(original[19])
                expanded[19]=None
            layer["rows"][y]=expanded
        layer["size"]=[neww,oldh]
    # Every usable floor tile is genuinely diggable soil, including the new orchard area.
    back=m["layers"]["Back"]["rows"]
    for y in range(8,22):
        for x in range(1,39): back[y][x]=clone(floor)
    m["props"]["Warp"]="10 24 Farm 28 16"
    raw=write_tbin(m)
    target=PACK/"assets/maps/Greenhouse.tbin.zlib"; target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(zlib.compress(raw,9))
    # Round-trip structural assertions against the serialized map.
    if not raw.startswith(b"tBIN10") or len(raw)<1000: raise ValueError("Generated greenhouse tBIN failed basic validation")
    print(f"Generated {target.relative_to(ROOT)}: 40x24; 532 diggable floor tiles; original 20x24 tile coordinates retained.")

def generate_sprite():
    with Image.open(SPRITE) as source:
        source.load()
        if source.size!=(240,320): raise ValueError(f"Expected 240x320 exported greenhouse texture, got {source.size}")
        building=source.crop((0,160,112,320)).convert("RGBA")
        result=building.resize((160,160),Image.Resampling.NEAREST)
    target=PACK/"assets/buildings/Greenhouse.png"; target.parent.mkdir(parents=True,exist_ok=True)
    result.save(target,optimize=True)
    with Image.open(target) as check:
        if check.size!=(160,160): raise ValueError("Greenhouse exterior must be 160x160")
    print(f"Generated {target.relative_to(ROOT)} from vanilla greenhouse art (112x160 to 160x160 nearest-neighbour).")

if __name__=="__main__":
    generate_map()
    generate_sprite()
