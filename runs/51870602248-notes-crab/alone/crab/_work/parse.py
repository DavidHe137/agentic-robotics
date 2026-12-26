import os, sys

LDRAW = "/home/runner/ld/ldraw"
CACHE = {}

def resolve(path, base=None):
    if os.path.isabs(path):
        return path if os.path.exists(path) else None
    cands = []
    p = path.replace("\\", os.sep)
    if base:
        cands.append(os.path.join(base, p))
    cands += [
        os.path.join(LDRAW, "parts", p),
        os.path.join(LDRAW, "parts", "s", p),
        os.path.join(LDRAW, "p", p),
        os.path.join(LDRAW, "p", "8", p),
        os.path.join(LDRAW, p),
    ]
    for c in cands:
        c2 = os.path.normpath(c)
        if os.path.exists(c2):
            return c2
    return None

def parse_dat(path, base=None):
    """Return flat list of (color, matrix, pts). matrix = full composed matrix (tx,ty,tz, a..i) mapping the local pts frame into this dat's frame.
    pts = list of points (x,y,z) in the item's own local frame."""
    path = resolve(path, base) if not os.path.exists(path) else os.path.normpath(path)
    if path in CACHE:
        return CACHE[path]
    CACHE[path] = None
    items = []
    if path is None or not os.path.exists(path):
        raise FileNotFoundError(path)
    sub_base = os.path.dirname(path)
    with open(path, "r", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("0 "): continue
            if line.startswith("!") or line.startswith("//"): continue
            toks = line.split()
            try: line_type = int(toks[0])
            except: continue
            if line_type == 1:
                color = toks[1]
                mat = [float(v) for v in toks[2:14]]
                file = toks[14] if len(toks) > 14 else None
                if file is None: continue
                sub = parse_dat(os.path.join(sub_base, file.replace("\\", os.sep)), sub_base)
                for color2, m2, pts in sub:
                    items.append((color, mat_mul_full(mat, m2) if m2 else mat, pts))
            elif line_type in (2,3,4,5):
                color = toks[1]
                np_ = {2:2, 3:3, 4:4, 5:5}[line_type]
                vals = [float(v) for v in toks[2:2+3*np_]]
                pts = [vals[i*3:(i+1)*3] for i in range(np_)]
                items.append((color, None, pts))
    CACHE[path] = items
    return items

def mat_mul(M):
    """Given a single 12-value matrix [tx,ty,tz, a..i], return it (helper for clarity)."""
    return M

def mat_mul_full(M1, M2):
    """Full composition of two 12-value matrices: result = M1 applied after M2.
    M1 = [tx1,ty1,tz1, R1(9 row-major)], M2 = [tx2,ty2,tz2, R2(9 row-major)].
    Result = [t, R] where R = R1 @ R2, t = R1 @ t2 + t1."""
    if M2 is None:
        return M1
    t1 = M1[:3]; R1 = M1[3:]
    t2 = M2[:3]; R2 = M2[3:]
    R = [0.0]*9
    for r in range(3):
        for c in range(3):
            s = 0.0
            for k in range(3):
                s += R1[r*3+k]*R2[k*3+c]
            R[r*3+c] = s
    t = [0.0]*3
    for r in range(3):
        s = t1[r]
        for k in range(3):
            s += R1[r*3+k]*t2[k]
        t[r] = s
    return t + R

def apply_mat(m, p):
    tx,ty,tz,a,b,c,d,e,f,g,h,i = m
    x,y,z = p
    return (a*x + b*y + c*z + tx,
            d*x + e*y + f*z + ty,
            g*x + h*y + i*z + tz)

def bbox(path, placement=None):
    items = parse_dat(path)
    minx=miny=minz=1e9; maxx=maxy=maxz=-1e9
    for color, m, pts in items:
        for p in pts:
            q = apply_mat(m, p) if m else p
            if placement is not None:
                q = apply_mat(placement, q)
            if q[0]<minx: minx=q[0]
            if q[1]<miny: miny=q[1]
            if q[2]<minz: minz=q[2]
            if q[0]>maxx: maxx=q[0]
            if q[1]>maxy: maxy=q[1]
            if q[2]>maxz: maxz=q[2]
    return minx,miny,minz,maxx,maxy,maxz

if __name__ == "__main__":
    for f in sys.argv[1:]:
        p = f if os.path.exists(f) else os.path.join(LDRAW, "parts", f)
        try:
            b = bbox(p)
            print(f, " -> x[%.1f..%.1f] y[%.1f..%.1f] z[%.1f..%.1f]" % b)
        except Exception as e:
            print(f, "ERROR", e)
