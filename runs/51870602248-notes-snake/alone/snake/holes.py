import re, sys
def parse_1(line):
    p = line.split()
    if p[0] != "1": return None
    color = int(p[1]); x=float(p[2]); y=float(p[3]); z=float(p[4])
    b = [float(v) for v in p[5:14]]
    part = " ".join(p[14:])
    return color, (x,y,z), b, part

for fname in sys.argv[1:]:
    print("="*20, fname)
    for line in open("ldraw/parts/"+fname):
        try: line = line.strip()
        except Exception: continue
        if not line or line.startswith("0"): continue
        if line.startswith("2") or line.startswith("4") or line.startswith("5") or line.startswith("3"): continue
        if not line.startswith("1 "): continue
        r = parse_1(line)
        if r is None: continue
        color,(x,y,z),b,part = r
        p = part.lower().replace("\\","/")
        if any(k in p for k in ("peghole","cyli","ring8","beamhole","npeghol","axlehol","cylo")):
            print(f"  holeref: {part} pos=({x:+.1f},{y:+.1f},{z:+.1f}) basis={b}")
