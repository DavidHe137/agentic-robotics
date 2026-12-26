import re, os, sys, math

LDRAW = "ldraw"

def mat_mul(A, B):
    # A, B are 3x3 lists-of-lists (rows)
    out = [[0.0]*3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            s = 0.0
            for k in range(3):
                s += A[i][k]*B[k][j]
            out[i][j] = s
    return out

def mat_vec(M, v):
    return [M[0][0]*v[0]+M[0][1]*v[1]+M[0][2]*v[2],
            M[1][0]*v[0]+M[1][1]*v[1]+M[1][2]*v[2],
            M[2][0]*v[0]+M[2][1]*v[1]+M[2][2]*v[2]]

def apply_transform(t, p):
    # t = (pos(3), R(3x3))
    v = mat_vec(t[1], p)
    return [v[i] + t[0][i] for i in range(3)]

def parse_file(path):
    """Return list of (type, payload) for geometry/type-1 lines."""
    items = []
    with open(path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('0'):
                continue
            parts = line.split()
            t = parts[0]
            if t == '1':
                color = int(parts[1]); x,y,z = float(parts[2]),float(parts[3]),float(parts[4])
                M = [list(map(float, parts[5+3*i:5+3*i+3])) for i in range(3)]
                filename = parts[14]
                items.append(('1', color, (x,y,z), M, filename))
            elif t in ('2','3','4','5'):
                pts = []
                tok = parts[2:]
                # format: type color x1 y1 z1 x2 y2 z2 [x3 y3 z3 x4 y4 z4]
                vals = list(map(float, tok))
                n = {2:2, 3:3, 4:4, 5:4}[int(t)]
                for i in range(n):
                    pts.append(vals[3*i:3*i+3])
                items.append((t, pts))
            elif t == '6':
                items.append((t, None))  # unsupported in our model (fail loudly if hit)
            elif t == '7' or t == '8':
                pass  # ignore
            else:
                print("WARN unhandled type", t, "in", path)
    return items

def resolve_path(base_parts_dir, ref):
    ref = ref.replace('\\','/')
    # ref like "s/3005s01.dat" relative to parts dir, or plain "3010.dat"
    p1 = os.path.join(base_parts_dir, ref)
    if os.path.exists(p1):
        return p1
    # relative to parts/ (e.g. "s/54200s01.dat" -> parts/s/...)
    p2 = os.path.join(base_parts_dir, ref)
    if os.path.exists(p2):
        return p2
    # parts
    p3 = os.path.join(LDRAW, 'parts', ref)
    if os.path.exists(p3):
        return p3
    # primitives dir
    p4 = os.path.join(LDRAW, 'p', ref)
    if os.path.exists(p4):
        return p4
    return None

def aabb_of_file(relpath, parts_dir, _cache={}):
    """Compute AABB (min,max) of the geometry in the part's local frame by expanding type-1 recursively."""
    if relpath in _cache: return _cache[relpath]
    path = resolve_path(parts_dir, relpath)
    if path is None:
        raise FileNotFoundError(relpath)
    minp = [float('inf')]*3; maxp = [float('-inf')]*3
    def upd(p):
        for i in range(3):
            minp[i] = min(minp[i], p[i]); maxp[i] = max(maxp[i], p[i])
    for item in parse_file(path):
        if item[0] == '1':
            _, color, pos, R, fname = item
            sub_path = resolve_path(parts_dir, fname)
            sub_min, sub_max = aabb_of_file(fname, parts_dir, _cache)
            # transform the sub-AABB by the type-1 matrix (scale/rotate). Use corners to get exact AABB.
            corners = [(x,y,z) for x in (sub_min[0],sub_max[0]) for y in (sub_min[1],sub_max[1]) for z in (sub_min[2],sub_max[2])]
            for c in corners:
                upd(apply_transform((pos, R), c))
        elif item[0] == '2':
            for p in item[1]: upd(p)
        elif item[0] in ('3','4','5'):
            for p in item[1]: upd(p)
        elif item[0] == '6':
            raise RuntimeError("type-6 unsupported in AABB computation: " + fname)
    _cache[relpath] = (minp, maxp)
    return minp, maxp

def part_aabb_world(relpath, pos, R, parts_dir):
    mn, mx = aabb_of_file(relpath, parts_dir)
    corners = [(x,y,z) for x in (mn[0],mx[0]) for y in (mn[1],mx[1]) for z in (mn[2],mx[2])]
    out = [[float('inf')]*3, [float('-inf')]*3]
    for c in corners:
        p = apply_transform((pos, R), c)
        for i in range(3):
            out[0][i] = min(out[0][i], p[i]); out[1][i] = max(out[1][i], p[i])
    return out[0], out[1]

if __name__ == '__main__':
    parts_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(LDRAW, 'parts')
    failures = 0
    for fn in sys.argv[2:] or ['3005.dat','3003.dat','3004.dat','3001.dat','3010.dat','3031.dat','3023b.dat','3024.dat','3022.dat','3020.dat','54200.dat','3039.dat']:
        try:
            mn, mx = aabb_of_file(fn, parts_dir)
            print(f"{fn:12s} AABB  x[{mn[0]:8.2f},{mx[0]:8.2f}]  y[{mn[1]:7.2f},{mx[1]:7.2f}]  z[{mx[2]:8.2f},{mx[2]:8.2f}]")
        except Exception as e:
            print(f"{fn:12s} ERROR: {e}")
            failures += 1
    sys.exit(0 if failures == 0 else 1)
