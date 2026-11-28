#!/usr/bin/env python3
"""Generate Roosthaven Coop assets from the uploaded vanilla references."""
import io, json, struct, zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
PACK=ROOT/"RobinExpanded"
REF=ROOT/"References"
IMAGE_REF=ROOT/"assets/Base64Images/20261128_114152/originals/Coop.png"

def read_map(data):
    if not data.startswith(b"tBIN10"): raise ValueError("Coop3.tbin isn't tBIN10")
    s=io.BytesIO(data[6:])
    def i():
        b=s.read(4)
        if len(b)!=4: raise ValueError("truncated tBIN integer")
        return struct.unpack("<i",b)[0]
    def u():
        b=s.read(1)
        if len(b)!=1: raise ValueError("truncated tBIN byte")
        return b[0]
    def st():
        n=i()
        if n<0 or n>1_000_000: raise ValueError("invalid tBIN string length")
        b=s.read(n)
        if len(b)!=n: raise ValueError("truncated tBIN string")
        return b.decode("utf-8")
    def v(): return [i(),i()]
    def p():
        out={}
        for _ in range(i()):
            k,t=st(),u()
            if t==0: value=bool(u())
            elif t==1: value=i()
            elif t==2:
                b=s.read(4)
                if len(b)!=4: raise ValueError("truncated tBIN float")
                value=struct.unpack("<f",b)[0]
            elif t==3: value=st()
            else: raise ValueError(f"unknown property type {t}")
            out[k]=value
        return out
    m={"id":st(),"description":st(),"props":p(),"sheets":{},"layers":{}}
    for _ in range(i()):
        k,d,img=st(),st(),st()
        m["sheets"][k]={"id":k,"description":d,"image":img,"size":v(),"tile_size":v(),"margin":v(),"spacing":v(),"props":p()}
    for _ in range(i()):
        k,vis,d=st(),bool(u()),st()
        size,tile,props=v(),v(),p()
        rows=[]; current=""
        for _y in range(size[1]):
            row=[]; x=0
            while x<size[0]:
                tag=chr(u())
                if tag=="N":
                    n=i()
                    if n<1 or x+n>size[0]: raise ValueError("invalid null tile run")
                    row.extend([None]*n); x+=n
                elif tag=="T": current=st()
                elif tag=="S": row.append({"sheet":current,"index":i(),"blend":u(),"props":p()}); x+=1
                elif tag=="A":
                    interval,n=i(),i(); frames=[]
                    for _f in range(n):
                        ft=chr(u())
                        if ft=="T": current=st()
                        elif ft=="S": frames.append({"sheet":current,"index":i(),"blend":u(),"props":p()})
                        else: raise ValueError("invalid animated tile")
                    row.append({"animation":{"interval":interval,"frames":frames,"props":p()}}); x+=1
                else: raise ValueError(f"unknown tile tag {tag}")
            rows.append(row)
        m["layers"][k]={"id":k,"visible":vis,"description":d,"size":size,"tile_size":tile,"props":props,"rows":rows}
    if s.read(1): raise ValueError("unexpected trailing tBIN data")
    return m

def write_map(m):
    out=bytearray(b"tBIN10")
    def i(x): out.extend(struct.pack("<i",x))
    def u(x): out.append(x&255)
    def st(x):
        b=x.encode("utf-8"); i(len(b)); out.extend(b)
    def v(x): i(x[0]); i(x[1])
    def p(x):
        i(len(x))
        for k,val in x.items():
            st(k)
            if isinstance(val,bool): u(0); u(int(val))
            elif isinstance(val,int): u(1); i(val)
            elif isinstance(val,float): u(2); out.extend(struct.pack("<f",val))
            else: u(3); st(str(val))
    st(m["id"]); st(m["description"]); p(m["props"])
    i(len(m["sheets"]))
    for x in m["sheets"].values():
        st(x["id"]); st(x["description"]); st(x["image"])
        v(x["size"]); v(x["tile_size"]); v(x["margin"]); v(x["spacing"]); p(x["props"])
    i(len(m["layers"]))
    for layer in m["layers"].values():
        st(layer["id"]); u(int(layer["visible"])); st(layer["description"])
        v(layer["size"]); v(layer["tile_size"]); p(layer["props"])
        for row in layer["rows"]:
            x=0; current=""
            while x<len(row):
                tile=row[x]
                if tile is None:
                    n=1
                    while x+n<len(row) and row[x+n] is None: n+=1
                    u(ord("N")); i(n); x+=n; continue
                if "animation" in tile:
                    a=tile["animation"]; u(ord("A")); i(a["interval"]); i(len(a["frames"]))
                    for frame in a["frames"]:
                        if frame["sheet"]!=current: u(ord("T")); st(frame["sheet"]); current=frame["sheet"]
                        u(ord("S")); i(frame["index"]); u(frame["blend"]); p(frame["props"])
                    p(a["props"]); x+=1; continue
                if tile["sheet"]!=current: u(ord("T")); st(tile["sheet"]); current=tile["sheet"]
                u(ord("S")); i(tile["index"]); u(tile["blend"]); p(tile["props"]); x+=1
    return bytes(out)

def generate_map():
    meta=json.loads((REF/"Coop3.json").read_text())
    if meta.get("header",{}).get("formatVersion")!=5 or meta.get("content",{}).get("export")!="Coop3.tbin":
        raise ValueError("Coop3.json doesn't describe Coop3.tbin")
    m=read_map((REF/"Coop3.tbin").read_bytes())
    if m["id"]!="Coop" or any(x["size"]!=[23,10] for x in m["layers"].values()):
        raise ValueError("expected vanilla 23x10 Coop3 reference")
    m["id"]="RoosthavenCoop"
    # The bottom doorway is centered in the expanded 23-tile room.
    m["props"]["Warp"]="11 22 Farm 21 11"
    m["props"]["ProduceArea"]="2 4 19 18"

    floor_template=next(
        tile for tile in m["layers"]["Back"]["rows"][9]
        if tile is not None and tile.get("sheet")=="Coop" and tile.get("index")==12
    )
    floor_tile=json.loads(json.dumps(floor_template))
    hay_scatter=next(
        tile for row in m["layers"]["Back"]["rows"] for tile in row
        if tile is not None and tile.get("sheet")=="Coop" and tile.get("index")==54
    )
    hay_scatter=json.loads(json.dumps(hay_scatter))
    wall_tile={"sheet":"Coop","index":48,"blend":0,"props":{}}

    # Fill the unused upper-right corner with the same vanilla wooden floor
    # tile used by the original Coop, eliminating the black void.
    back=m["layers"]["Back"]
    for y in range(3):
        for x in range(23):
            if back["rows"][y][x] is None and 0<x<22:
                back["rows"][y][x]=json.loads(json.dumps(floor_tile))

    # Preserve the vanilla hay-stack artwork, but relocate it to the lower
    # right of the expanded room. It must remain within rows 19-21.
    hay=[row[14:23] for row in back["rows"][6:9]]
    if not any(tile is not None for row in hay for tile in row):
        raise ValueError("couldn't find the vanilla hay stack in Coop3 Back layer")
    for y in range(6,9):
        back["rows"][y][14:23]=[json.loads(json.dumps(floor_tile)) for _ in range(9)]

    for name,layer in m["layers"].items():
        old=layer["rows"]
        added=[]
        for _ in range(13):
            if name=="Back":
                # Continue the wooden floor, not the stray decorative tile
                # at x=8 which caused a repeating vertical hay-like column.
                row=json.loads(json.dumps(old[9]))
                row[8]=json.loads(json.dumps(floor_tile))
                # x=2 is the vanilla doorway column and carries an NPCBarrier
                # property; do not repeat it down the whole inserted floor.
                row[2]=json.loads(json.dumps(floor_tile))
                added.append(row)
            elif name in ("Buildings","Front"):
                # Extend the plain vanilla side-wall edge tiles down both sides.
                row=[None]*23
                row[0]=json.loads(json.dumps(old[7][0]))
                row[22]=json.loads(json.dumps(old[7][22]))
                added.append(row)
            else:
                added.append([None]*23)
        layer["rows"]=old[:9]+added+old[9:]
        layer["size"]=[23,23]

    # Keep the original hay-stack artwork in the lower-right area.
    for offset,row in enumerate(hay):
        back["rows"][19+offset][14:23]=row

    # The vanilla Coop3 Front layer has a wall-edge row at y=8 (the bottom wall
    # of the original 10-row room). Row insertion happens below it, so it was
    # left floating across the middle of the expanded room as a large stray
    # line with a gap at x=2. Replace it with the plain side-wall row above it.
    front=m["layers"]["Front"]["rows"]
    front[8]=[json.loads(json.dumps(tile)) for tile in front[7]]

    # Scatter real vanilla hay artwork (never the plank-seam tile index 54).
    # Clump templates are copied from vanilla hay already in the Back layer.
    plain_floor={12,52,53,54,55,56}
    def clone(t): return json.loads(json.dumps(t))
    clump2=[[clone(t) for t in back["rows"][r][1:3]] for r in (4,5)]
    clump3=[[clone(t) for t in back["rows"][r][8:11]] for r in (7,8)]
    tuft=clone(back["rows"][21][16])
    if tuft.get("index")!=22:
        raise ValueError("expected vanilla hay tuft tile 22 in the relocated hay stack")
    def place(x,y,block):
        for dy,row in enumerate(block):
            for dx,tile in enumerate(row):
                cur=back["rows"][y+dy][x+dx]
                if cur is None or cur.get("sheet")!="Coop" or cur.get("index") not in plain_floor or cur.get("props"):
                    raise ValueError(f"hay placement at {x+dx},{y+dy} would overwrite a non-floor tile")
                back["rows"][y+dy][x+dx]=clone(tile)
    # Keep clear of the trough rows (<=4), the exit aisle (x9-13,y19-21) and
    # the relocated hay stack (x14-22,y19-21).
    for x,y in ((3,11),(7,16),(18,12),(12,14)): place(x,y,clump2)
    for x,y in ((14,10),(4,19),(17,16)): place(x,y,clump3)
    for x,y in ((8,9),(11,11),(20,10),(2,14),(15,13),(9,18),(6,13),(19,15),
                (13,17),(21,18),(5,22-1),(14,6),(20,5),(5,6),(16,8)):
        place(x,y,[[tuft]])

    # Close the former bottom-left entrance completely. Rebuild a continuous
    # vanilla bottom wall, then place the three-tile centered doorway.
    # The player doorway remains distinct from the animal door on the exterior.
    for layer_name in ("Buildings","Front"):
        bottom=m["layers"][layer_name]["rows"][22]
        left_frame=json.loads(json.dumps(bottom[1]))
        right_frame=json.loads(json.dumps(bottom[3]))
        for x in range(1,22):
            bottom[x]=json.loads(json.dumps(wall_tile))
        bottom[10]=left_frame
        bottom[11]=None
        bottom[12]=right_frame

    # Fill the full interior floor to the bottom wall; only the centered
    # doorway threshold is exposed through the wall.
    for x in range(1,22):
        back["rows"][22][x]=json.loads(json.dumps(floor_tile))
    path_row=m["layers"]["Paths"]["rows"][22]
    old_path=path_row[2]
    path_row[2]=None
    path_row[11]=old_path

    raw=write_map(m)
    check=read_map(raw)
    if check["id"]!="RoosthavenCoop" or any(x["size"]!=[23,23] for x in check["layers"].values()):
        raise ValueError("expanded map round-trip failed")
    target=PACK/"assets/maps/RoosthavenCoop.tbin.zlib"
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(zlib.compress(raw,9))
    print(f"Generated {target.relative_to(ROOT)}: {len(raw)} raw bytes; 23x23 continuous Coop room, centered doorway, stray mid-room wall line removed, real hay scattered")
 
def generate_sprite():
    """Extend the genuine vanilla Coop texture to the Grand Barn's 9-tile width."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required to resize the original vanilla Coop texture") from exc

    if not IMAGE_REF.is_file():
        raise FileNotFoundError(IMAGE_REF)

    vanilla=json.loads((REF/"Buildings.json").read_text())
    coop=vanilla["Coop"]
    source_rect=coop["SourceRect"]
    if coop["Size"] != [6,3] or coop["HumanDoor"] != [1,2]:
        raise ValueError("vanilla Coop exterior layout reference changed")
    if (source_rect["X"],source_rect["Y"],source_rect["Width"],source_rect["Height"]) != (0,0,96,112):
        raise ValueError(f"unexpected vanilla Coop source rectangle: {source_rect}")

    with Image.open(IMAGE_REF) as original:
        original.load()
        if original.size != (128,128):
            raise ValueError(f"expected original vanilla Coop.png to be 128x128, got {original.size}")
        # The 96x112 rectangle is the actual vanilla building. Enlarge only
        # that artwork horizontally to 144x112, using nearest-neighbour pixel
        # scaling so no new shapes, colors, or hand-drawn details are introduced.
        building=original.crop((0,0,96,112)).convert("RGBA")
        enlarged=building.resize((144,112),Image.Resampling.NEAREST)
        # The two-tile animal opening needs a full 32x16 closed frame and
        # a full 32x16 open frame. Scale the vanilla source frames horizontally
        # to cover both tiles without leaving an uncovered collision strip.
        result=Image.new("RGBA",(144,128),(0,0,0,0))
        result.alpha_composite(enlarged,(0,0))
        closed_frame=original.crop((0,112,16,128)).convert("RGBA").resize((32,16),Image.Resampling.NEAREST)
        open_frame=original.crop((16,112,32,128)).convert("RGBA").resize((32,16),Image.Resampling.NEAREST)
        result.alpha_composite(closed_frame,(0,112))
        result.alpha_composite(open_frame,(32,112))

    target=PACK/"assets/buildings/RoosthavenCoop.png"
    target.parent.mkdir(parents=True,exist_ok=True)
    result.save(target,optimize=True)
    with Image.open(target) as check:
        if check.size != (144,128):
            raise ValueError(f"generated Coop texture has wrong dimensions: {check.size}")
        # Verify that the output building is exactly the nearest-neighbour
        # enlargement of the real vanilla source, not a recreated drawing.
        expected=building.resize((144,112),Image.Resampling.NEAREST)
        if check.convert("RGBA").crop((0,0,144,112)).tobytes() != expected.tobytes():
            raise ValueError("generated Coop exterior differs from the scaled vanilla source")
        if check.convert("RGBA").crop((0,112,32,128)).tobytes() != closed_frame.tobytes():
            raise ValueError("scaled vanilla Coop closed animal-door frame is incorrect")
        if check.convert("RGBA").crop((32,112,64,128)).tobytes() != open_frame.tobytes():
            raise ValueError("scaled vanilla Coop open animal-door frame is incorrect")
    print(f"Generated {target.relative_to(ROOT)} from original vanilla Coop.png: 96x112 -> 144x112 (nearest-neighbour), 32px animal-door frames verified")

if __name__=="__main__":
    try:
        generate_map()
        generate_sprite()
        print("Roosthaven Coop assets generated from Coop3, Coop3.json, Buildings.json, and Coop.png references.")
    except Exception as exc:
        print(f"::error title=Roosthaven asset generator::{type(exc).__name__}: {exc}", flush=True)
        raise
