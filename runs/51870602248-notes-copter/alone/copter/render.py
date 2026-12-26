#!/usr/bin/env python3
"""LDraw parser/renderer (painter-algorithm orthographic)."""
import sys, os, math

LIB = os.path.join(os.getcwd(), 'ldraw')

PALETTE = {
    0: (255,255,255), 1: (20,20,20), 2: (0,85,191), 3: (228,0,43), 4: (35,120,65),
    5: (255,213,0), 6: (90,45,130), 7: (254,138,24), 8: (146,212,0), 9: (75,54,33),
    10: (160,165,168), 11: (0,168,225), 12: (224,0,135), 13: (88,88,91), 14: (241,122,133),
    15: (255,204,102), 16: (222,233,242), 17: (179,227,239), 18: (94,33,145), 19: (55,33,98),
    20: (150,50,41), 21: (255,128,128), 22: (128,211,255), 23: (180,220,255), 24: (150,150,150),
    25: (194,235,214), 26: (173,74,65), 27: (65,143,96), 28: (23,100,191), 30: (90,65,50),
}

def color_rgb(color):
    """color: int palette index or (r,g,b) tuple for hex colors."""
    if isinstance(color, tuple):
        return color
    return PALETTE.get(color, (200, 120, 0))

LIB_ROOT = os.path.join(os.getcwd(), 'ldraw')

def find_part(filename, base_dir):
    rel = filename.replace('\\', '/')
    base = os.path.join(base_dir, rel)
    cands = []
    if rel.startswith('s/') or rel.startswith('p/'):
        cands += [os.path.join(base_dir, rel), os.path.join(base_dir, 'parts', rel)]
    cands += [base, os.path.join(base_dir, os.path.basename(rel))]
    cands += [os.path.join(base_dir, 's', os.path.basename(rel))]
    cands += [os.path.join(base_dir, 'p', os.path.basename(rel))]
    cands += [os.path.join(LIB_ROOT, 'parts', rel), os.path.join(LIB_ROOT, 'parts', os.path.basename(rel))]
    cands += [os.path.join(LIB_ROOT, 'parts', 's', os.path.basename(rel))]
    cands += [os.path.join(LIB_ROOT, 'p', rel), os.path.join(LIB_ROOT, 'p', os.path.basename(rel))]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None

def parse_color(token):
    t = token.strip()
    if t.startswith('0x') or t.startswith('0X'):
        h = int(t, 16)
        r = (h >> 16) & 0xff; g = (h >> 8) & 0xff; b = h & 0xff
        return (r, g, b)
    return int(t)

class Parser:
    def __init__(self):
        self.cache = {}

    def load(self, filename, base_dir):
        path = find_part(filename, base_dir)
        if path is None:
            raise FileNotFoundError(f'Cannot resolve: {filename} (from {base_dir})')
        abspath = os.path.abspath(path)
        if abspath in self.cache:
            return self.cache[abspath]
        polys = []
        d = os.path.dirname(path)
        with open(path, 'r', errors='replace') as f:
            for raw in f:
                line = raw.strip()
                if not line: continue
                parts = line.split()
                try: typ = int(parts[0])
                except ValueError: continue
                if typ == 0: continue
                elif typ == 1:
                    color = parse_color(parts[1])
                    tx, ty, tz = float(parts[2]), float(parts[3]), float(parts[4])
                    rows = []
                    for r in range(3):
                        rows.append((float(parts[5+r*3]), float(parts[6+r*3]), float(parts[7+r*3])))
                    fname = None
                    for j in range(14, min(len(parts), 14+60)):
                        cand = ' '.join(parts[j:])
                        if find_part(cand, d):
                            fname = cand; break
                    if fname is None:
                        fname = ' '.join(parts[14:])
                    child = self.load(fname, d)
                    for cp in child:
                        newpts = []
                        for (x, y, z) in cp[0]:
                            wx = rows[0][0]*x + rows[1][0]*y + rows[2][0]*z + tx
                            wy = rows[0][1]*x + rows[1][1]*y + rows[2][1]*z + ty
                            wz = rows[0][2]*x + rows[1][2]*y + rows[2][2]*z + tz
                            newpts.append((wx, wy, wz))
                        polys.append((newpts, color))
                elif typ in (2, 3, 4, 5):
                    color = parse_color(parts[1]); idx = 2
                    if typ == 2:
                        n = 2
                    elif typ == 3:
                        n = 3
                    elif typ == 4:
                        n = 4
                    else:  # typ == 5: count derived from remaining fields
                        n = (len(parts) - 2) // 3
                    if not (n >= 2 and n * 3 == len(parts) - 2):
                        continue
                    pts = [tuple(map(float, parts[idx+i*3:idx+i*3+3])) for i in range(n)]
                    polys.append((pts, color))
        self.cache[abspath] = polys
        return polys

def transform_poly(polys, mat, t):
    out = []
    for pts, color in polys:
        newpts = []
        for (x, y, z) in pts:
            newpts.append((mat[0][0]*x + mat[1][0]*y + mat[2][0]*z + t[0],
                           mat[0][1]*x + mat[1][1]*y + mat[2][1]*z + t[1],
                           mat[0][2]*x + mat[1][2]*y + mat[2][2]*z + t[2]))
        out.append((newpts, color))
    return out

def parse_model(path, base_dir):
    p = Parser()
    polys = []
    with open(path, 'r', errors='replace') as f:
        for raw in f:
            line = raw.strip()
            if not line: continue
            parts = line.split()
            try: typ = int(parts[0])
            except ValueError: continue
            if typ == 0: continue
            elif typ == 1:
                color = parse_color(parts[1])
                tx, ty, tz = float(parts[2]), float(parts[3]), float(parts[4])
                rows = []
                for r in range(3):
                    rows.append((float(parts[5+r*3]), float(parts[6+r*3]), float(parts[7+r*3])))
                fname = None
                for j in range(14, min(len(parts), 14+60)):
                    cand = ' '.join(parts[j:])
                    if find_part(cand, base_dir):
                        fname = cand; break
                if fname is None:
                    fname = ' '.join(parts[14:])
                child = p.load(fname, base_dir)
                for cp in child:
                    newpts = []
                    for (x, y, z) in cp[0]:
                        newpts.append((rows[0][0]*x + rows[1][0]*y + rows[2][0]*z + tx,
                                       rows[0][1]*x + rows[1][1]*y + rows[2][1]*z + ty,
                                       rows[0][2]*x + rows[1][2]*y + rows[2][2]*z + tz))
                    polys.append((newpts, color))
            elif typ in (2, 3, 4, 5):
                color = parse_color(parts[1]); idx = 2
                if typ == 2: n = 2
                elif typ == 3: n = 3
                elif typ == 4: n = 4
                else: n = (len(parts) - 2) // 3
                if not (n >= 2 and n * 3 == len(parts) - 2):
                    continue
                pts = [tuple(map(float, parts[idx+i*3:idx+i*3+3])) for i in range(n)]
                polys.append((pts, color))
    return polys

def project(pt, yaw, pitch):
    x, y, z = pt
    cy, sy = math.cos(yaw), math.sin(yaw)
    x2 = cy*x + sy*z
    z2 = -sy*x + cy*z
    y2 = y
    cr, sr = math.cos(pitch), math.sin(pitch)
    y3 = cr*y2 - sr*z2
    z3 = sr*y2 + cr*z2
    return (x2, y3, z3)

class Renderer:
    def __init__(self, w=1100, h=780):
        self.w, self.h = w, h
        self.canvas = bytearray(w*h*3)
        for y in range(h):
            for x in range(w):
                i = (y*w+x)*3
                self.canvas[i] = 246; self.canvas[i+1] = 246; self.canvas[i+2] = 249

    def blend_px(self, x, y, r, g, b, a):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y*self.w+x)*3
            cr, cg, cb = self.canvas[i], self.canvas[i+1], self.canvas[i+2]
            self.canvas[i]   = int(r*a + cr*(1-a))
            self.canvas[i+1] = int(g*a + cg*(1-a))
            self.canvas[i+2] = int(b*a + cb*(1-a))

    def draw_triangle(self, p1, p2, p3, r, g, b, alpha=1.0):
        w, h = self.w, self.h
        m = max(int(min(p1[0],p2[0],p3[0]))-1, 0)
        M = min(int(max(p1[0],p2[0],p3[0]))+2, w-1)
        nn = max(int(min(p1[1],p2[1],p3[1]))-1, 0)
        N = min(int(max(p1[1],p2[1],p3[1]))+2, h-1)
        v0 = p2[1]-p3[1]; v1 = p3[1]-p1[1]; v2 = p1[1]-p2[1]
        v3 = p2[0]-p3[0]; v4 = p3[0]-p1[0]; v5 = p1[0]-p2[0]
        denom = v0*v5 - v3*v2
        if abs(denom) < 1e-12:
            return
        for y in range(nn, N+1):
            v7 = y - p3[1]
            for x in range(m, M+1):
                v6 = x - p3[0]
                s = (v5*v7 - v2*v6)/denom
                t = (v3*v7 - v0*v6)/denom
                if s < -0.002 or t < -0.002 or s+t > 1.002:
                    continue
                self.blend_px(x, y, r, g, b, alpha)

    def draw_line(self, p1, p2, base, alpha=0.9, width=2):
        x0, y0 = p1; x1, y1 = p2
        dx = x1-x0; dy = y1-y0
        length = math.hypot(dx, dy)
        steps = max(1, int(length*2))
        r, g, b = base
        for i in range(steps+1):
            t = i/steps
            x = int(x0 + dx*t); y = int(y0 + dy*t)
            for ox in range(-width//2, width//2+1):
                for oy in range(-width//2, width//2+1):
                    self.blend_px(x+ox, y+oy, r, g, b, alpha)

    def write_ppm(self, path):
        with open(path, 'wb') as f:
            f.write(f'P6\n{self.w} {self.h}\n255\n'.encode())
            f.write(bytes(self.canvas))

def render(polys, path_out, w=1100, h=780, yaw=math.radians(-32), pitch=math.radians(24),
           light=(0.5, 0.8, 0.35)):
    view = []
    for pts, color in polys:
        vp = [project(p, yaw, pitch) for p in pts]
        view.append((vp, color))
    allv = []
    for vp, c in view:
        allv.extend(vp)
    xs = [v[0] for v in allv]; ys = [v[1] for v in allv]; zs = [v[2] for v in allv]
    cx = (min(xs)+max(xs))/2; cy = (min(ys)+max(ys))/2
    spanx = max(xs)-min(xs); spany = max(ys)-min(ys)
    scale = min((w-100)/max(spanx,1e-6), (h-100)/max(spany,1e-6))

    renderer = Renderer(w, h)
    L = tuple(x/math.sqrt(sum(x*x for x in light)) for x in light)

    draw_list = []
    for vp, color in view:
        n = len(vp)
        base = color_rgb(color)
        transparent = (isinstance(color, int) and color == 16)
        if n == 2:
            draw_list.append(('line', vp, base, transparent, sum(p[2] for p in vp)/2))
            continue
        for i in range(1, n-1):
            tri = [vp[0], vp[i], vp[i+1]]
            v1 = (tri[1][0]-tri[0][0], tri[1][1]-tri[0][1], tri[1][2]-tri[0][2])
            v2 = (tri[2][0]-tri[0][0], tri[2][1]-tri[0][1], tri[2][2]-tri[0][2])
            nx = v1[1]*v2[2]-v1[2]*v2[1]
            ny = v1[2]*v2[0]-v1[0]*v2[2]
            nz = v1[0]*v2[1]-v1[1]*v2[0]
            nl = math.sqrt(nx*nx+ny*ny+nz*nz)
            if nl < 1e-9: nx, ny, nz = 0, 1, 0
            else: nx/=nl; ny/=nl; nz/=nl
            d = abs(nx*L[0]+ny*L[1]+nz*L[2])
            shade = 0.42 + 0.58*d
            draw_list.append(('tri', tri, (int(base[0]*shade), int(base[1]*shade), int(base[2]*shade)),
                              transparent, sum(p[2] for p in tri)/3))

    draw_list.sort(key=lambda item: -item[4])

    for item in draw_list:
        if item[0] == 'tri':
            kind, tri, (r,g,b), transparent, depth = item
            a = [(w/2 + (p[0]-cx)*scale, h/2 - (p[1]-cy)*scale) for p in tri]
            renderer.draw_triangle(a[0], a[1], a[2], r, g, b, alpha=0.45 if transparent else 1.0)
        else:
            kind, vp, base, transparent, depth = item
            a = [(w/2 + (p[0]-cx)*scale, h/2 - (p[1]-cy)*scale) for p in vp]
            renderer.draw_line(a[0], a[1], base, alpha=0.5 if transparent else 0.85, width=2)

    renderer.write_ppm(path_out)

def main():
    if len(sys.argv) < 2:
        print('Usage: render.py model.ldr [out.ppm] [yaw_deg] [pitch_deg]')
        sys.exit(1)
    model = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'render.ppm'
    yaw = math.radians(float(sys.argv[3])) if len(sys.argv) > 3 else math.radians(-32)
    pitch = math.radians(float(sys.argv[4])) if len(sys.argv) > 4 else math.radians(24)
    polys = parse_model(model, os.path.dirname(os.path.abspath(model)) or '.')
    print(f'parsed {len(polys)} polygons')
    render(polys, out, yaw=yaw, pitch=pitch)
    print('wrote', out)

if __name__ == '__main__':
    main()
