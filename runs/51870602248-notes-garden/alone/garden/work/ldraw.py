import re, math, os, sys

LIB = os.path.join(os.environ.get('LDRAW_LIB','/home/runner/out/alone/garden/ldraw'))

def parse_file(path, memo, ctx):
    """Return list of (matrix4, list of primitives bbox info)"""
    key = os.path.normpath(path)
    if key in memo: return memo[key]
    if key in ctx: raise ValueError("cycle "+path)
    ctx.add(key)
    lines = []
    with open(path, 'r', errors='replace') as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln.startswith('0'):
                # comment/metadata line (could be '0 ' or type-0)
                if ln.startswith('0 ') or ln.startswith('0') and not ln[0].isdigit():
                    pass
                # type-0 comment lines always start with '0 '
                continue
            toks = ln.split()
            t = toks[0]
            if t in ('1','2','3','4','5'):
                lines.append(ln)
            elif t == '0':
                continue
            else:
                # unknown line: skip silently
                continue
    ctx.remove(key)
    memo[key] = (lines,)
    return memo[key]

def parse_line(ln):
    toks = ln.split()
    t = toks[0]
    if t == '1':
        # 1 <color> <x> <y> <z> <m00..m22 9 values> <filename>
        color = int(toks[1])
        x,y,z = float(toks[2]), float(toks[3]), float(toks[4])
        m = [float(v) for v in toks[5:14]]
        fn = toks[14]
        nlines = len(toks) - 15
        if nlines > 1:
            # filename may contain spaces? LDraw filenames can't. But be safe:
            fn = ' '.join(toks[14:])
        return ('1', color, x, y, z, m, fn)
    elif t == '2':
        # 2 <color> <x1> <y1> <z1> <x2> <y2> <z2>
        color = int(toks[1]); verts = [float(v) for v in toks[2:8]]
        return ('2', color, verts)
    elif t == '3':
        color = int(toks[1]); verts = [float(v) for v in toks[2:14]]
        return ('3', color, verts)
    elif t == '4':
        color = int(toks[1]); verts = [float(v) for v in toks[2:26]]
        return ('4', color, verts)
    elif t == '5':
        color = int(toks[1])
        return ('5', color, [])
    return (t,)

def mat_mul(A,B):
    # A, B are 3x3 row-major lists
    out = [[0.0]*3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            s = 0.0
            for k in range(3):
                s += A[i][k]*B[k][j]
            out[i][j] = s
    return out

def mat_vec(M, v):
    return [M[i][0]*v[0]+M[i][1]*v[1]+M[i][2]*v[2] for i in range(3)]

class PartGeo:
    def __init__(self):
        self.bbox_min = [math.inf]*3
        self.bbox_max = [-math.inf]*3
        self.stud_positions = []  # approximate stud positions (local)
    def add_point(self, p):
        for i in range(3):
            if p[i] < self.bbox_min[i]: self.bbox_min[i] = p[i]
            if p[i] > self.bbox_max[i]: self.bbox_max[i] = p[i]
    def merge(self, other):
        if other.bbox_min[0] <= self.bbox_min[0]: pass
        for i in range(3):
            if other.bbox_min[i] < self.bbox_min[i]: self.bbox_min[i] = other.bbox_min[i]
            if other.bbox_max[i] > self.bbox_max[i]: self.bbox_max[i] = other.bbox_max[i]

def process(path, mat, t, memo, ctx, depth=0):
    """mat: 3x3 row-major relative to root; t: 3-vector offset"""
    path = path.replace('/', os.sep)
    if not os.path.isabs(path):
        path = os.path.join(LIB, 'parts' if not path.startswith(('p/','s/')) else '', path)
        # handle p/ and s/ subfolders: they're inside ldraw/p and ldraw/parts/s
        if path.startswith(os.path.join(LIB,'parts')) is False:
            pass
        path = os.path.join(LIB, 'parts', path)
    key = os.path.normpath(path)
    mkey = (key, tuple(v for row in mat for v in row), tuple(round(t[i],6) for i in range(3)))
    if mkey in memo:
        return memo[mkey]
    if key in ctx:
        return PartGeo()
    ctx.add(key)
    # load lines
    lines = []
    with open(key, 'r', errors='replace') as f:
        for ln in f:
            ln = ln.strip()
            if not ln: continue
            if ln[0].isdigit():
                lines.append(ln)
    result = PartGeo()
    for ln in lines:
        parsed = parse_line(ln)
        if parsed[0] == '1':
            _, color, x, y, z, m, fn = parsed
            # child transform: childlocal = mat * (local_m) with offset = mat*(local_t) + t
            child_mat = mat_mul(mat, [m[0:3], m[3:6], m[6:9]])
            child_t = [mat[i][0]*x + mat[i][1]*y + mat[i][2]*z + t[i] for i in range(3)]
            # child filename: relative to same parts dir
            fn_n = fn.replace('\\', '/')
            base = os.path.dirname(key)
            child_path = os.path.join(base, fn_n)
            if not os.path.exists(child_path):
                # primitive or s-path at lib root
                child_path = os.path.join(os.path.dirname(base), fn_n)  # in parts/ itself
            if not os.path.exists(child_path):
                child_path = os.path.join(LIB, 'p', fn_n)
            if not os.path.exists(child_path):
                child_path = os.path.join(LIB, 'parts', fn_n.lstrip('s/').replace('s/','s/',1))
            if not os.path.exists(child_path):
                # final fallback: look in parts dir directly
                child_path = os.path.join(LIB, 'parts', os.path.basename(fn_n))
            sub = process(child_path, child_mat, child_t, memo, ctx, depth+1)
            result.merge(sub)
        elif parsed[0] == '2':
            _, color, verts = parsed
            for i in range(0, 6, 3):
                v = verts[i:i+3]
                p = mat_vec(mat, v)
                p = [p[i]+t[i] for i in range(3)]
                result.add_point(p)
        elif parsed[0] == '3':
            _, color, verts = parsed
            for i in range(0, len(verts), 3):
                v = verts[i:i+3]
                p = mat_vec(mat, v)
                p = [p[i]+t[i] for i in range(3)]
                result.add_point(p)
        elif parsed[0] == '4':
            _, color, verts = parsed
            for i in range(0, len(verts), 3):
                v = verts[i:i+3]
                p = mat_vec(mat, v)
                p = [p[i]+t[i] for i in range(3)]
                result.add_point(p)
        elif parsed[0] == '5':
            # skip triangle-strip geometry; bounds covered by type-2/3/4 edges
            pass
    ctx.remove(key)
    memo[mkey] = result
    return result

def bbox_of(partfile, lib=None):
    global LIB
    if lib: LIB = lib
    p = os.path.join(LIB, 'parts', partfile)
    memo = {}
    res = process(p, [[1,0,0],[0,1,0],[0,0,1]], [0,0,0], memo, set())
    mn, mx = res.bbox_min, res.bbox_max
    return mn, mx

if __name__ == '__main__':
    for pf in sys.argv[1:]:
        print('='*20, pf)
        mn, mx = bbox_of(pf)
        print('  min', [round(v,2) for v in mn])
        print('  max', [round(v,2) for v in mx])
        print('  size', [round(mx[i]-mn[i],2) for i in range(3)])
