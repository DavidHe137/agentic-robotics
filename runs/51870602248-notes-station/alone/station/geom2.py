import os, re
import sys

LIB = 'ldraw'

class Part:
    def __init__(self, path):
        self.path = path
        self.lines = []
        self.dir = os.path.dirname(os.path.abspath(path))
        with open(path) as f:
            for ln in f:
                ln = ln.strip()
                if not ln or ln.startswith('0') or ln.startswith('//') or ln.startswith('0 //'):
                    continue
                if ln.startswith('0 //'):
                    continue
                if ln.startswith('1'):
                    parts = ln.split()
                    try:
                        t = int(parts[0])
                    except ValueError:
                        continue
                    if t == 1:
                        self.lines.append(parts)
                    elif t in (2,3,4,5):
                        self.lines.append(parts)
                    continue
                parts = ln.split()
                try:
                    t = int(parts[0])
                except ValueError:
                    continue
                if t in (2,3,4,5):
                    self.lines.append(parts)

_cache = {}
def get_part(path):
    if path not in _cache:
        _cache[path] = Part(path)
    return _cache[path]

def resolve(file, ref_dir_abspath):
    file = file.replace('\\', '/')
    cand = os.path.normpath(os.path.join(ref_dir_abspath, file))
    if os.path.exists(cand):
        return cand
    # search relative to <ref_dir>/parts, <ref_dir>/p (subfile paths like s/foo.dat)
    d = os.path.dirname(ref_dir_abspath)
    for root in (d, os.path.join(d, 's'), ref_dir_abspath, os.path.dirname(ref_dir_abspath), LIB):
        cand = os.path.normpath(os.path.join(root, file))
        if os.path.exists(cand):
            return cand
    # relative to 'parts' dir and 'p' dir anywhere
    for root in (os.path.join(LIB, 'parts'), os.path.join(LIB, 'p')):
        cand = os.path.normpath(os.path.join(root, file))
        if os.path.exists(cand):
            return cand
    return None

def apply_mat(m9, v):
    return (
        m9[0]*v[0] + m9[1]*v[1] + m9[2]*v[2],
        m9[3]*v[0] + m9[4]*v[1] + m9[5]*v[2],
        m9[6]*v[0] + m9[7]*v[1] + m9[8]*v[2],
    )

def add_point(mn, mx, w):
    if mn is None:
        return [w[0],w[1],w[2]], [w[0],w[1],w[2]]
    for i in range(3):
        if w[i] < mn[i]: mn[i] = w[i]
        if w[i] > mx[i]: mx[i] = w[i]
    return mn, mx

def merge(mn1, mx1, mn2, mx2):
    if mn1 is None: return mn2, mx2
    if mn2 is None: return mn1, mx1
    return [min(a,b) for a,b in zip(mn1,mn2)], [max(a,b) for a,b in zip(mx1,mx2)]

_abs_cache = {}
def aabb_file(abs_path, m9, t, depth=0):
    key = (abs_path, tuple(round(x,6) for x in m9), tuple(round(x,6) for x in t))
    if key in _abs_cache:
        return _abs_cache[key]
    part = get_part(abs_path)
    mn, mx = None, None
    for parts in part.lines:
        t0 = int(parts[0])
        if t0 == 1:
            color = int(parts[1])
            sx, sy, sz = float(parts[2]), float(parts[3]), float(parts[4])
            m9l = [float(parts[5+k]) for k in range(9)]
            file = parts[14]
            resolved = resolve(file, part.dir)
            if resolved is None:
                # try relative to cwd
                resolved = file
                if not os.path.exists(resolved):
                    raise FileNotFoundError(f'unresolved file {file} in {abs_path}')
            # new matrix = m9 * m9l ; new translation = t + m9 * (m9l*0 + (sx,sy,sz))
            newm = [0]*9
            for r in range(3):
                for c in range(3):
                    newm[r*3+c] = m9[r*3+0]*m9l[0*3+c] + m9[r*3+1]*m9l[1*3+c] + m9[r*3+2]*m9l[2*3+c]
            newt = [t[r] + m9[r*3+0]*sx + m9[r*3+1]*sy + m9[r*3+2]*sz for r in range(3)]
            smn, smx = aabb_file(resolved, newm, newt, depth+1)
            mn, mx = merge(mn, mx, smn, smx)
        else:
            # geometry line: vertex count from token count
            n = (len(parts) - 2) // 3
            for i in range(0, len(parts)-2, 3):
                v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                w = apply_mat(m9, v)
                w = (w[0]+t[0], w[1]+t[1], w[2]+t[2])
                mn, mx = add_point(mn, mx, w)
    if mn is None:
        return [0,0,0],[0,0,0]
    _abs_cache[key] = (mn, mx)
    return mn, mx

def part_aabb(file, m9=None, t=(0,0,0)):
    if m9 is None:
        m9 = [1,0,0,0,1,0,0,0,1]
    resolved = file
    if not os.path.exists(resolved):
        resolved = resolve(file, LIB)
        if resolved is None:
            resolved = resolve(file, LIB+'/parts')
    mn, mx = aabb_file(resolved, m9, list(t))
    return mn, mx

if __name__ == '__main__':
    import sys
    files = sys.argv[1:]
    for f in files:
        full = os.path.join(LIB, 'parts', f) if not os.path.exists(f) else f
        if not os.path.exists(full):
            full = os.path.join(LIB, f)
        if not os.path.exists(full):
            print(f, 'NOT FOUND'); continue
        mn, mx = part_aabb(full)
        print(f, 'min=', [round(v,2) for v in mn], 'max=', [round(v,2) for v in mx], 'size=', [round(mx[i]-mn[i],2) for i in range(3)])
