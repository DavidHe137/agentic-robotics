import sys, math

def parse_file(path, seen=None):
    if seen is None: seen = set()
    key = path
    if key in seen: return None
    seen.add(key)
    try:
        lines = open(path, 'r', errors='ignore').read().splitlines()
    except Exception as e:
        return None
    tris = []  # list of ((x,y,z),(x,y,z),(x,y,z)) in local frame
    for ln in lines:
        ln = ln.strip()
        if not ln or ln.startswith('0') or ln.startswith('1') and False:
            pass
        if ln.startswith('0') or ln.startswith('1') is False and ln.startswith('2') is False and ln.startswith('3') is False and ln.startswith('4') is False and ln.startswith('5') is False:
            pass
        if ln.startswith('0'):
            continue
        tok = ln.split()
        try:
            t = int(tok[0])
        except Exception:
            continue
        if t == 1:
            color = int(tok[1])
            x = float(tok[2]); y = float(tok[3]); z = float(tok[4])
            m = [float(v) for v in tok[5:14]]
            fname = tok[14].replace('\\','/')
            # resolve relative to ldraw/parts or ldraw/p
            import os
            for base in ('ldraw/parts/', 'ldraw/p/', ''):
                p = base + fname
                if os.path.exists(p):
                    sub = parse_file(p, seen)
                    if sub:
                        cols = [(m[0],m[1],m[2]), (m[3],m[4],m[5]), (m[6],m[7],m[8])]
                        for (a,b,c) in sub:
                            def tf(p):
                                return (cols[0][0]*p[0]+cols[1][0]*p[1]+cols[2][0]*p[2]+x,
                                        cols[0][1]*p[0]+cols[1][1]*p[1]+cols[2][1]*p[2]+y,
                                        cols[0][2]*p[0]+cols[1][2]*p[1]+cols[2][2]*p[2]+z)
                            tris.append((tf(a), tf(b), tf(c)))
                    break
        elif t == 4:
            pts = []
            for i in range(2, 14, 3):
                pts.append((float(tok[i]), float(tok[i+1]), float(tok[i+2])))
            # quad = two triangles
            tris.append((pts[0], pts[1], pts[2]))
            tris.append((pts[0], pts[2], pts[3]))
        elif t == 5:
            pts = []
            for i in range(2, 14, 3):
                pts.append((float(tok[i]), float(tok[i+1]), float(tok[i+2])))
            tris.append((pts[0], pts[1], pts[2]))
            tris.append((pts[0], pts[2], pts[3]))
        elif t == 2:
            pts = []
            for i in range(2, len(tok), 3):
                pts.append((float(tok[i]), float(tok[i+1]), float(tok[i+2])))
            for i in range(1, len(pts)-1):
                tris.append((pts[0], pts[i], pts[i+1]))
        elif t == 3:
            pts = []
            for i in range(2, len(tok), 3):
                pts.append((float(tok[i]), float(tok[i+1]), float(tok[i+2])))
            for i in range(1, len(pts)-1):
                tris.append((pts[0], pts[i], pts[i+1]))
    return tris

def bbox(tris):
    if not tris: return None
    xs, ys, zs = [], [], []
    for t in tris:
        for p in t:
            xs.append(p[0]); ys.append(p[1]); zs.append(p[2])
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

if __name__ == '__main__':
    import os
    os.chdir('/home/runner/ld' if False else '.')
    for name in sys.argv[1:]:
        p = 'ldraw/parts/' + name if not name.endswith('.dat') else 'ldraw/parts/' + name
        tris = parse_file(p)
        if tris is None: print(name, 'PARSE FAILED'); continue
        bb = bbox(tris)
        if bb:
            print(f"{name}: x[{bb[0]:.1f},{bb[1]:.1f}] y[{bb[2]:.1f},{bb[3]:.1f}] z[{bb[4]:.1f},{bb[5]:.1f}]  (dx={bb[1]-bb[0]:.1f} dy={bb[3]-bb[2]:.1f} dz={bb[5]-bb[4]:.1f})")
