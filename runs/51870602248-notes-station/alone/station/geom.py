import re, os

class Part:
    def __init__(self, path):
        self.path = path
        self.lines = []
        with open(path) as f:
            for ln in f:
                ln = ln.strip()
                if not ln or ln.startswith('0') or ln.startswith('//') or ln.startswith('0 //'):
                    continue
                if ln.startswith('0 //'):
                    continue
                parts = ln.split()
                if not parts:
                    continue
                t = int(parts[0])
                if t == 0:
                    continue
                self.lines.append(parts)
    def file_norm(self, file):
        # resolve relative file path; search in parts dir and p dir relative to this file's dir
        d = os.path.dirname(self.path)
        cand = os.path.normpath(os.path.join(d, file))
        if os.path.exists(cand):
            return cand
        # external refs like s\3001s01.dat or box5.dat resolution:
        cand2 = os.path.normpath(os.path.join('parts', file))
        cand2b = os.path.normpath(os.path.join('parts', file.replace('\\','/')))
        if os.path.exists(cand2):
            return cand2
        if os.path.exists(cand2b):
            return cand2b
        cand3 = os.path.normpath(os.path.join('p', file))
        cand3b = os.path.normpath(os.path.join('p', file.replace('\\','/')))
        if os.path.exists(cand3):
            return cand3
        if os.path.exists(cand3b):
            return cand3b
        return None

_cache = {}
def get_part(path):
    if path not in _cache:
        _cache[path] = Part(path)
    return _cache[path]

# matrix = list of 9 row-major; translation = 3
def apply_mat(m9, v):
    # v = (x,y,z) tuple
    return (
        m9[0]*v[0] + m9[1]*v[1] + m9[2]*v[2],
        m9[3]*v[0] + m9[4]*v[1] + m9[5]*v[2],
        m9[6]*v[0] + m9[7]*v[1] + m9[8]*v[2],
    )

def aabb_local(parts_list, path_base, m9, t, deep=0):
    """Return AABB (min,max) of a list of type-1 lines in their local (unit) space,
       transformed by (m9,t) applied to the part origin."""
    mn = None; mx = None
    for parts in parts_list:
        t0 = int(parts[0])
        if t0 == 1:
            color = int(parts[1])
            x,y,z = float(parts[2]), float(parts[3]), float(parts[4])
            m9 = [float(parts[5+k]) for k in range(9)]
            file = parts[14]
            # combine: world = m_outer * m_local * local + (t_outer + m_outer*t_inner)
            # Here parts_list is the ref list for one part at a specific (m,t) applied by caller.
            # We pass m9/t as the *combined* transform for this sub-part.
            # call get_part for file
            f = get_part(file)
            # We need resolution relative to the dir of the file that contains it
            for sub in f.lines:
                tsub = int(sub[0])
                if tsub == 1:
                    newm = [0]*9
                    newt = [0]*3
                    # transform the sub-part's own m/t by (m9,t)
                    sm9 = [float(sub[5+k]) for k in range(9)]
                    sx, sy, sz = float(sub[2]), float(sub[3]), float(sub[4])
                    # newm = m9 * sm9 (3x3)
                    newm = [0]*9
                    for r in range(3):
                        for c in range(3):
                            newm[r*3+c] = m9[r*3+0]*sm9[0*3+c] + m9[r*3+1]*sm9[1*3+c] + m9[r*3+2]*sm9[2*3+c]
                    newt = [0]*3
                    for r in range(3):
                        # t' = t + m9 * (sm9 * 0 + s)  (where s = (sx,sy,sz))
                        newt[r] = t[r] + m9[r*3+0]*sx + m9[r*3+1]*sy + m9[r*3+2]*sz
                    # normalize: hmm, actually need to also account for local coordinate of the point
                    # the local coord of sub-part's faces is combined with sm9; eeee, we handle by recursive calls.
                    # Simplest: treat sub-part coordinates recursively by calling aabb_local with newm/newt
                    smn, smx = get_aabb_for_file(file if os.path.exists(file) else resolve_from(file, path_base), newm, newt, deep+1)
                    mn, mx = merge(mn, mx, smn, smx)
        elif t0 in (2,3,4,5):
            # parse points (and colors) from the command itself
            # format: <type> <color>(<material>) <pt x3>...
            color = int(parts[1])
            idx = 2
            pts = []
            for i in range(2, len(parts)):
                # color may appear twice (solid + optional material) -> second color numeric? no:
                # e.g. "4 16 40 8 40 ..." is 4 vertices * 3 coords = 12 numbers
                pass
            # handle per type below
            if t0 == 4:
                # 4 vertices -> 12 numbers
                for i in range(0, 12, 3):
                    v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                    w = apply_mat(m9, v); mn, mx = add_point(mn, mx, w)
            elif t0 == 3:
                for i in range(0, (len(parts)-2)*1, 3):
                    # color may have been two tokens (color + material?) -- assume all remaining are points
                    if 2+i+2 >= len(parts): break
                    v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                    w = apply_mat(m9, v); mn, mx = add_point(mn, mx, w)
            elif t0 == 2:
                for i in range(0, len(parts)-2, 3):
                    if 2+i+2 >= len(parts): break
                    v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                    w = apply_mat(m9, v); mn, mx = add_point(mn, mx, w)
            elif t0 == 5:
                # 5 vertices -> 15 numbers
                for i in range(0, 15, 3):
                    if 2+i+2 >= len(parts): break
                    v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                    a, b = w = (0,0,0), (0,0,0)
                    w = apply_mat(m9, v); mn, mx = add_point(mn, mx, w)
    return mn, mx

def add_point(mn, mx, w):
    if mn is None:
        return [w[0],w[1],w[2]], [w[0],w[1],w[2]]
    mn = [min(mn[0],w[0]), min(mn[1],w[1]), min(mn[2],w[2])]
    mx = [max(mx[0],w[0]), max(mx[1],w[1]), max(mx[2],w[2])]
    return mn, mx

def merge(mn1, mx1, mn2, mx2):
    if mn1 is None: return mn2, mx2
    if mn2 is None: return mn1, mx1
    return [min(mn1[i],mn2[i]) for i in range(3)], [max(mx1[i],mx2[i]) for i in range(3)]

def resolve_from(file, path_base):
    global LIBROOT
    d = os.path.dirname(path_base)
    for root in (d, LIBROOT+'/parts', LIBROOT+'/p', LIBROOT, '.'):
        cand = os.path.normpath(os.path.join(root, file.replace('\\','/')))
        if os.path.exists(cand):
            return cand
    return file
LIBROOT = 'ldraw'

_abs_cache = {}
def get_aabb_for_file(file, m9, t, deep=0):
    key = (file, tuple(m9), tuple(t))
    if key in _abs_cache:
        return _abs_cache[key]
    if os.path.exists(file):
        part = get_part(file)
        # combine part transform (m9,t) with each internal type-1 line relative to this file
        mn, mx = aabb_local_internal(part, m9, t, deep)
    else:
        # resolve relative to parts/ or p/
        f = resolve_from(file, '.')
        if os.path.exists(f):
            return get_aabb_for_file(f, m9, t, deep)
        raise FileNotFoundError(file)
    _abs_cache[key] = (mn, mx)
    return mn, mx

def aabb_local_internal(part, m9, t, deep=0):
    mn, mx = None, None
    for parts in part.lines:
        t0 = int(parts[0])
        if t0 == 1:
            m9l = [float(parts[5+k]) for k in range(9)]
            sx, sy, sz = float(parts[2]), float(parts[3]), float(parts[4])
            # new matrix = m9 * m9l (3x3 mult)
            newm = [0]*9
            for r in range(3):
                for c in range(3):
                    newm[r*3+c] = m9[r*3+0]*m9l[0*3+c] + m9[r*3+1]*m9l[1*3+c] + m9[r*3+2]*m9l[2*3+c]
            # new translation = t + m9 * (m9l * 0 + s) -> t + m9 * s (m9l applied to s? no!)
            # local point p -> world = m9 * (m9l * p + s) + t = (m9*m9l) p + (m9*s + t)
            newt = [t[r] + m9[r*3+0]*sx + m9[r*3+1]*sy + m9[r*3+2]*sz for r in range(3)]
            # the point p coordinates used for 3D type-1 lines are the *local* coords from the file,
            # which already includes the file's internal transforms. So recursing with file (m9l,s)
            # relative to (m9,t) is exactly what we did.
            resolved = resolve_from(parts[14], part.path)
            smn, smx = get_aabb_for_file(resolved, newm, newt, deep+1)
            mn, mx = merge(mn, mx, smn, smx)
        elif t0 == 4:
            # 4-vertex quad: 12 coords
            for i in range(0, 12, 3):
                v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                w = apply_mat(m9, v); w = tuple(w[i]+t[i] for i in range(3))
                mn, mx = add_point(mn, mx, w)
        elif t0 == 3:
            for i in range(0, len(parts)-2, 3):
                if 2+i+2 >= len(parts): break
                v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                w = apply_mat(m9, v); w = tuple(w[i]+t[i] for i in range(3))
                mn, mx = add_point(mn, mx, w)
        elif t0 == 2:
            # 2 vertices +? type-2 is 3 vertices? LDraw type-2: polygon 3-9 vertices. Use all coords.
            for i in range(0, len(parts)-2, 3):
                if 2+i+2 >= len(parts): break
                v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                w = apply_mat(m9, v); w = tuple(w[i]+t[i] for i in range(3))
                mn, mx = add_point(mn, mx, w)
        elif t0 == 5:
            # type-5: 5 points (15 coords)
            for i in range(0, min(15, len(parts)-2), 3):
                if 2+i+2 >= len(parts): break
                v = (float(parts[2+i]), float(parts[3+i]), float(parts[4+i]))
                w = apply_mat(m9, v); w = tuple(w[i]+t[i] for i in range(3))
                mn, mx = add_point(mn, mx, w)
    return mn, mx

def part_aabb(file, m9, t):
    return get_aabb_for_file(file, m9, t, 0)
