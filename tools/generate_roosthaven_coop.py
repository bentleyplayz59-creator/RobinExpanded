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
    m["props"]["Warp"]="4 23 Farm 21 11"
    m["props"]["ProduceArea"]="2 4 19 18"
    for name,layer in m["layers"].items():
        old=layer["rows"]; added=[]
        for _ in range(13):
            if name=="Back": added.append(json.loads(json.dumps(old[9])))
            elif name in ("Buildings","Front"):
                row=[None]*23; row[0]=old[4][0]; row[22]=old[4][22]; added.append(row)
            else: added.append([None]*23)
        layer["rows"]=old[:9]+added+old[9:]
        layer["size"]=[23,23]
    raw=write_map(m)
    check=read_map(raw)
    if check["id"]!="RoosthavenCoop" or any(x["size"]!=[23,23] for x in check["layers"].values()):
        raise ValueError("expanded map round-trip failed")
    target=PACK/"assets/maps/RoosthavenCoop.tbin.zlib"
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(zlib.compress(raw,9))
    print(f"Generated {target.relative_to(ROOT)}: {len(raw)} raw bytes")

def generate_sprite():
    if not IMAGE_REF.is_file(): raise FileNotFoundError(IMAGE_REF)
    header=IMAGE_REF.read_bytes()[:24]
    if header[:8]!=bytes((137,80,78,71,13,10,26,10)): raise ValueError("Coop.png reference is not PNG")
    rw,rh=struct.unpack(">II",header[16:24])
    vanilla=json.loads((REF/"Buildings.json").read_text())
    if vanilla["Coop"]["SourceRect"]["Width"]!=rw or vanilla["Coop"]["SourceRect"]["Height"]!=rh:
        raise ValueError("Coop.png doesn't match vanilla Buildings.json source rectangle")
    if vanilla["Coop"]["Size"]!=[6,3] or vanilla["Coop"]["HumanDoor"]!=[1,2]:
        raise ValueError("vanilla Coop exterior layout reference changed")
    # Indexed pixel-art palette based on the reference coop's timber, roof, and green trim.
    palette=[(0,0,0,0),(45,27,18,255),(67,39,25,255),(112,64,31,255),(138,81,38,255),(169,104,46,255),(193,132,60,255),(224,173,82,255),(116,64,24,255),(154,87,34,255),(189,122,50,255),(69,97,42,255),(109,132,56,255),(232,196,107,255),(91,70,50,255),(33,21,15,255)]
    w,h=144,128; px=bytearray(w*h)
    def put(x,y,c):
        if 0<=x<w and 0<=y<h: px[y*w+x]=c
    def rect(x,y,ww,hh,c):
        for yy in range(y,y+hh):
            for xx in range(x,x+ww): put(xx,yy,c)
    def line(x0,y0,x1,y1,c):
        dx,sx=abs(x1-x0),1 if x0<x1 else -1; dy,sy=-abs(y1-y0),1 if y0<y1 else -1; err=dx+dy
        while True:
            put(x0,y0,c)
            if (x0,y0)==(x1,y1): break
            e=2*err
            if e>=dy: err+=dy; x0+=sx
            if e<=dx: err+=dx; y0+=sy
    def poly(points,c):
        for y in range(min(p[1] for p in points),max(p[1] for p in points)+1):
            xs=[]
            for j,(x1,y1) in enumerate(points):
                x2,y2=points[(j+1)%len(points)]
                if (y1<=y<y2) or (y2<=y<y1): xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
            xs.sort()
            for j in range(0,len(xs)-1,2):
                for x in range(int(xs[j]+0.999),int(xs[j+1])+1): put(x,y,c)
    def frame(x,y,ww,hh,a,b):
        rect(x,y,ww,hh,a); rect(x+2,y+2,ww-4,hh-4,b)
    def window(x):
        frame(x,69,18,19,2,7); rect(x+4,73,10,11,13); rect(x+8,73,2,11,2)
        rect(x+4,78,10,2,2); rect(x+5,74,3,3,7)
    def door(x,y,ww,hh):
        frame(x,y,ww,hh,1,4); rect(x+4,y+4,ww-8,hh-8,3)
        for xx in range(x+7,x+ww-4,7): line(xx,y+5,xx,y+hh-5,5)
        line(x+4,y+hh//2,x+ww-4,y+hh//2,2); rect(x+ww-7,y+hh//2-1,2,3,7)
    rect(4,106,136,6,2)
    poly([(3,57),(67,5),(77,5),(141,57),(134,65),(72,18),(10,65)],1)
    poly([(9,55),(69,10),(75,10),(135,55),(128,61),(72,20),(16,61)],9)
    for y in range(18,54,7):
        span=(y-10)*1.27; line(max(9,int(72-span)),y,min(135,int(72+span)),y,10)
        for x in range(max(13,int(72-span+5)),min(131,int(72+span)),13): line(x,y-2,x+5,y-2,8)
    line(72,8,72,53,2); line(69,10,12,55,10); line(75,10,132,55,10)
    poly([(17,56),(72,22),(127,56)],4)
    for y in range(34,55,7): line(34-(y-34),y,110+(y-34),y,5)
    rect(16,55,112,56,1); rect(19,58,106,50,4)
    for x in range(23,124,10): line(x,59,x,106,3); line(x+2,60,x+2,105,5)
    rect(16,55,112,6,11); rect(18,57,108,2,12); rect(16,62,5,44,2); rect(123,62,5,44,2)
    for x in range(25,120,24): rect(x,62,3,42,5); line(x+1,64,x+1,102,6)
    window(28); window(98); rect(44,76,32,35,2); door(48,78,24,33)
    rect(51,81,18,26,4); line(60,82,60,105,3); rect(66,93,2,3,7)
    rect(92,91,22,20,2); rect(95,94,16,16,3)
    for x in range(97,111,4): line(x,95,x,108,5)
    rect(84,61,16,5,11); rect(86,62,12,2,12); rect(60,29,24,5,2); rect(63,31,18,2,7)
    rect(69,25,6,8,5); rect(70,26,4,5,7); line(24,62,44,77,2); line(120,62,100,77,2)
    rect(14,103,116,5,2); rect(17,108,110,4,14)
    for x in range(20,126,16): rect(x,108,8,2,5)
    rect(66,39,12,10,2); rect(68,41,8,6,13); line(72,41,72,47,2); line(68,44,76,44,2)
    rect(0,112,16,16,1); rect(2,114,12,12,4)
    for y in range(116,126,4): line(3,y,12,y,5)
    rect(12,119,2,2,7); rect(16,112,16,16,2); rect(18,114,12,12,15)
    rect(18,114,3,12,5); rect(21,114,2,12,3); rect(24,114,6,12,2); rect(19,119,2,2,7)
    scan=b"".join(b"\0"+bytes(px[y*w:(y+1)*w]) for y in range(h))
    def chunk(kind,data): return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    ihdr=struct.pack(">IIBBBBB",w,h,8,3,0,0,0)
    plte=bytes(c for rgba in palette for c in rgba[:3]); trns=bytes([0]+[255]*15)
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"PLTE",plte)+chunk(b"tRNS",trns)+chunk(b"IDAT",zlib.compress(scan,9))+chunk(b"IEND",b"")
    target=PACK/"assets/buildings/RoosthavenCoop.png"; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(png)
    print(f"Generated {target.relative_to(ROOT)}: {w}x{h}")

if __name__=="__main__":
    try:
        generate_map()
        generate_sprite()
        print("Roosthaven Coop assets generated from Coop3, Coop3.json, Buildings.json, and Coop.png references.")
    except Exception as exc:
        print(f"::error title=Roosthaven asset generator::{type(exc).__name__}: {exc}", flush=True)
        raise
