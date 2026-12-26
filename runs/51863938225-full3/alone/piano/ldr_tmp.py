import sys, math, functools

LDRAW = "/home/runner/ld/ldraw"

def read_lines(path):
    with open(path, 'r', errors='replace') as f:
        lines = f.read().splitlines()
    return lines

def tokens(line):
    # split but normalise paths
    return line.split()

@functools.lru_cache(maxsize=None)
def load_part(rel):
    """rel: e.g. 'parts/3001.dat' (relative to LDRAW) or filename."""
    # try direct relative, then parts/, then p/
    candidates = []
    if rel.endswith('.dat') or rel.endswith('.ldr'):
        pass
    rel_fix = rel.replace('\\', '/')
    if rel_fix.startswith('parts/') or rel_fix.startswith('p/') or rel_fix.startswith('models/'):
        candidates = [rel_fix]
    else:
        candidates = [rel_fix, 'parts/' + rel_fix, 'p/' + rel_fix, 'parts/s/' + rel_fix]
    for c in candidates:
        p = LDRAW + '/' + c
        try:
            return read_lines(p)
        except FileNotFoundError:
            continue
    # try parts/s/ with subdir prefix like s/3001s01.dat
    p = LDRAW + '/parts/s/' + rel_fix
    try:
        return read_lines(p)
    except FileNotFoundError:
        raise FileNotFoundError('Cannot resolve ' + rel + ' (tried ' + ', '.join(candidates) + ')')

def transform(matrix, vec):
    # column-major: m = [c1x,c1y,c1z, c2x,c2y,c2z, c3x,c3y,c3z]
    x, y, z = vec
    mx, my, mz = matrix[0], matrix[1], matrix[2]
    ax, ay, az = matrix[3], matrix[4], matrix[5]
    bx, by, bz = matrix[6], matrix[7], matrix[8]
    return (mx*x + ax*y + bx*z,
            my*x + ay*y + by*z,
            mz*x + az*y + bz*z)

def mul_matrix(a, b):
    # column-major composition a*b: c = a * b
    out = [0.0]*9
    for col in range(3):
        for row in range(3):
            acc = 0.0
            for k in range(3):
                # a[row, k] * b[k, col]
                ac = a[row + 3*k]
                bc = b[k + 3*col]
                acc += ac * bc
            out[row + 3*col] = acc
    return out

def apply_part(parts, lines, color, ox, oy, oz, matrix):
    """parts: list of (kind, data) with kind in 'poly4','poly3','line2','part'"""
    for line in lines:
        line = line.strip()
        if not line or line.startswith('0'):
            continue
        toks = line.split()
        try:
            ltype = int(toks[0])
        except ValueError:
            continue
        if ltype == 0:
            continue
        if ltype == 1:
            # part reference
            pcolor = int(toks[1])
            ox2, oy2, oz2 = float(toks[2]), float(toks[3]), float(toks[4])
            m = [float(t) for t in toks[5:14]]
            fname = toks[14]
            # world transform: origin + matrix @ local
            # first scale subpart: world = local * (world matrix) + offset
            world_m = mul_matrix(matrix, m)
            # world offset = origin + matrix @ pos
            pos = transform(matrix, (ox2, oy2, oz2))
            world_origin = (ox + pos[0], oy + pos[1], oz + pos[2])
            sub = load_part(fname)
            apply_part(parts, sub, pcolor, world_origin[0], world_origin[1], world_origin[2], world_m)
        elif ltype == 2:
            color2 = int(toks[1])
            pts = [float(t) for t in toks[2:]]
            mx, my, mz = pts[0:3]
            ax, ay, az = pts[3:6]
            world_pts = [transform(matrix, (mx,my,mz)), transform(matrix, (ax,ay,az))]
            world_pts = [(world_pts[i][0]+ox, world_pts[i][1]+oy, world_pts[i][2]+oz) for i in range(2)]
            parts.append(('line2', (color2, world_pts)))
        elif ltype == 3:
            # triangle fan
            color2 = int(toks[1])
            pts = [float(t) for t in toks[2:]]
            # center is first 3, then points in 3-blocks
            n = (len(pts) - 3) // 3
            cx, cy, cz = pts[0:3]
            center = transform(matrix, (cx, cy, cz))
            center = (center[0]+ox, center[1]+oy, center[2]+oz)
            poly = []
            for i in range(n):
                p = transform(matrix, (pts[3 + 3*i], pts[4 + 3*i], pts[5 + 3*i]))
                poly.append((p[0]+ox, p[1]+oy, p[2]+oz))
            parts.append(('fan3', (color2, center, poly)))
        elif ltype == 4:
            # filled polygon
            color2 = int(toks[1])
            pts = [float(t) for t in toks[2:]]
            n = (len(pts)) // 3
            poly = []
            for i in range(n):
                p = transform(matrix, (pts[3*i], pts[3*i+1], pts[3*i+2]))
                poly.append((p[0]+ox, p[1]+oy, p[2]+oz))
            parts.append(('poly4', (color2, poly)))
        elif ltype == 5:
            # polygon 2-color; attempt: tokens are 3 floats (color shades?) then points
            # Format in LDraw: `5 <color1> <color2> <points...>` (like type 4)
            color2 = int(toks[1])
            color3 = int(toks[2]) if len(toks) > 3 and not toks[2].lstrip('-').replace('.','').isdigit() else None
            pts = []
            # try: skip second color, then points
            rest = toks[3:] if (len(toks) > 3 and toks[2].isdigit()) else toks[2:]
            try:
                pts = [float(t) for t in rest]
            except ValueError:
                continue
            n = len(pts) // 3
            poly = []
            for i in range(n):
                p = transform(matrix, (pts[3*i], pts[3*i+1], pts[3*i+2]))
                poly.append((p[0]+ox, p[1]+oy, p[2]+oz))
            parts.append(('poly5', (color2, poly)))
        else:
            continue

def parse_top(model_ldr, top_matrix=None, top_origin=None):
    parts = []
    lines = read_lines(model_ldr)
    for line in lines:
        line = line.strip()
        if not line or line.startswith('0'):
            continue
        toks = line.split()
        try:
            ltype = int(toks[0])
        except ValueError:
            continue
        if ltype == 1:
            pcolor = int(toks[1])
            ox, oy, oz = float(toks[2]), float(toks[3]), float(toks[4])
            m = [float(t) for t in toks[5:14]]
            fname = toks[14]
            sub = load_part(fname)
            apply_part(parts, sub, pcolor, ox, oy, oz, m)
        # ignore others
    return parts

def aabb(parts):
    xs, ys, zs = [], [], []
    for kind, data in parts:
        if kind == 'line2':
            _, pts = data
            for p in pts:
                xs.append(p[0]); ys.append(p[1]); zs.append(p[2])
        elif kind == 'fan3' or kind == 'poly4' or kind == 'poly5':
            _, center, poly = data if kind == 'fan3' else (data[0], None, data[1])
            if kind == 'fan3':
                poly = center[0:0]  # unused
            poly2 = data[2] if kind == 'fan3' else data[1]
            for p in ([center] if kind == 'fan3' else []) + poly2:
                xs.append(p[0]); ys.append(p[1]); zs.append(p[2])
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)) if xs else None

if __name__ == '__main__':
    parts = parse_top('/home/runner/ld/ldraw/models/pyramid.ldr')
    bb = aabb(parts)
    print('pyramid bbox:', bb)
