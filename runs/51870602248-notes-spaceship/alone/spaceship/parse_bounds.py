import sys, os
from functools import lru_cache

LDRAWD = 'ldraw'
P = os.path.join(LDRAWD, 'parts')
PRIM = os.path.join(LDRAWD, 'p')

def load_file(path):
    with open(path, 'r', errors='replace') as f:
        return f.read().splitlines()

def add(a,b): return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def scale(v,s): return (v[0]*s,v[1]*s,v[2]*s)
def matvec(M,v):
    # M is 3x3 list of 3 columns
    return (M[0][0]*v[0]+M[1][0]*v[1]+M[2][0]*v[2],
            M[0][1]*v[0]+M[1][1]*v[1]+M[2][1]*v[2],
            M[0][2]*v[0]+M[1][2]*v[1]+M[2][2]*v[2])

def type1(line):
    toks = line.split()
    color = int(toks[1]); x,y,z = float(toks[2]), float(toks[3]), float(toks[4])
    sx = (float(toks[5]), float(toks[6]), float(toks[7]))
    sy = (float(toks[8]), float(toks[9]), float(toks[10]))
    sz = (float(toks[11]), float(toks[12]), float(toks[13]))
    M = [sx, sy, sz]
    return color, (x,y,z), M, toks[14]

@lru_cache(maxsize=None)
def bounds_of(fname):
    path = os.path.join(P, fname)
    if not os.path.exists(path):
        # subfile: fname may be like 's\3004s01.dat'
        if fname.startswith('s\\'):
            path = os.path.join(P, fname.replace('\\','/'))
        else:
            path = os.path.join(P, 's', fname)
    if not os.path.exists(path):
        path2 = os.path.join(PRIM, fname)
        if os.path.exists(path2):
            path = path2
        else:
            # maybe direct in parts
            path3 = os.path.join(P, fname)
            if os.path.exists(path3): path = path3
            else:
                raise FileNotFoundError(fname)
    return bounds_lines(load_file(path))

def bounds_lines(lines):
    mn = None; mx = None
    def upd(p):
        nonlocal mn, mx
        if mn is None: mn = list(p); mx = list(p); return
        for i in range(3):
            mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
    for ln in lines:
        ln = ln.strip()
        if not ln or ln.startswith('0') or ln.startswith(';'): continue
        toks = ln.split()
        t = toks[0]
        if t == '1':
            try:
                color, pos, M, file = type1(ln)
                sub = bounds_of(file)
                if sub is None: continue
                mn_s, mx_s = sub
                for x in (mn_s[0], mx_s[0]):
                    for y in (mn_s[1], mx_s[1]):
                        for z in (mn_s[2], mx_s[2]):
                            p = add(pos, matvec(M, (x,y,z)))
                            upd(p)
            except Exception:
                pass
        elif t == '4':
            try:
                vals = [float(x) for x in toks[2:]]
                for i in range(4):
                    upd((vals[i*3], vals[i*3+1], vals[i*3+2]))
            except Exception: pass
        elif t == '3':
            try:
                vals = [float(x) for x in toks[2:]]
                p1 = (vals[0],vals[1],vals[2]); p2 = (vals[3],vals[4],vals[5])
                ru = vals[6]
                for p in (p1,p2):
                    for dx in (-ru,ru):
                        for dy in (-ru,ru):
                            for dz in (-ru,ru):
                                upd((p[0]+dx,p[1]+dy,p[2]+dz))
            except Exception: pass
        elif t == '5':
            try:
                vals = [float(x) for x in toks[2:]]
                c = (vals[0],vals[1],vals[2]); r = vals[3]
                for dx in (-r,r):
                    for dy in (-r,r):
                        for dz in (-r,r):
                            upd((c[0]+dx,c[1]+dy,c[2]+dz))
            except Exception: pass
    if mn is None: return None
    return tuple(mn), tuple(mx)

for f in sys.argv[1:]:
    try:
        b = bounds_of(f)
        if b is None: print(f'{f}: EMPTY'); continue
        mn, mx = b
        print(f'{f}: min=({mn[0]:.1f},{mn[1]:.1f},{mn[2]:.1f}) max=({mx[0]:.1f},{mx[1]:.1f},{mx[2]:.1f}) size=({mx[0]-mn[0]:.1f},{mx[1]-mn[1]:.1f},{mx[2]-mn[2]:.1f})')
    except Exception as e:
        print(f'{f}: ERROR {e}')
