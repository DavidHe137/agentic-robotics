#!/usr/bin/env python3
"""Minimal pure-Python LDraw parser: type-1 submodel tree + types 2/3/4/5 point collections.
Used to compute bounding boxes of catalogue parts and check leaf references.
"""
import re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', 'ldraw'))

def mat_apply(m, p, t=(0,0,0)):
    x,y,z = p
    tx,ty,tz = t
    nx = m[0]*x + m[1]*y + m[2]*z + tx
    ny = m[3]*x + m[4]*y + m[5]*z + ty
    nz = m[6]*x + m[7]*y + m[8]*z + tz
    return (nx,ny,nz)

def mul_m(a, b):
    out = [0.0]*9
    for r in range(3):
        for c in range(3):
            s = 0.0
            for k in range(3):
                s += a[r*3+k] * b[k*3+c]
            out[r*3+c] = s
    return out

def parse_lines(text):
    """Yield (type, tokens) for each non-empty line."""
    for raw in text.splitlines():
        line = raw.replace('\r','').strip()
        if not line:
            continue
        tok = line.split()
        t = int(tok[0])
        if t == 1:
            weight = int(tok[1])
            tx, ty, tz = float(tok[2]), float(tok[3]), float(tok[4])
            m = [float(tok[5+i]) for i in range(9)]
            filename = ' '.join(tok[14:])
            yield (1, weight, tx, ty, tz, m, filename)
        elif t in (2,3,4,5):
            yield (t, int(tok[1]), [float(x) for x in tok[2:]])
        elif t == 0:
            continue
        else:
            yield (t, None, tok)

def resolve(fn, including_dir):
    fn2 = fn.replace('\\', '/')
    cand = []
    # 1. relative to including file
    cand.append(os.path.normpath(os.path.join(including_dir, fn2)))
    # 2. relative to parts/
    cand.append(os.path.normpath(os.path.join(ROOT, 'parts', fn2)))
    # 3. relative to p/
    cand.append(os.path.normpath(os.path.join(ROOT, 'p', fn2)))
    for c in cand:
        if os.path.exists(c):
            return c
    return None

def bounds_for(path, matrix=None, translation=(0,0,0), errors=None, depth=0):
    """Return list of (minx,miny,minz,maxx,maxy,maxz) unions (single entry)."""
    path = os.path.normpath(path)
    if matrix is None: matrix = [1,0,0,0,1,0,0,0,1]
    if errors is None: errors = []
    text = open(path, 'r', errors='replace').read()
    minx = miny = minz = float('inf'); maxx = maxy = maxz = float('-inf')
    def add_point(pt):
        nonlocal minx, miny, minz, maxx, maxy, maxz
        x,y,z = pt
        if x < minx: minx = x
        if y < miny: miny = y
        if z < minz: minz = z
        if x > maxx: maxx = x
        if y > maxy: maxy = y
        if z > maxz: maxz = z
    including_dir = os.path.dirname(path)
    for parsed in parse_lines(text):
        t = parsed[0]
        if t == 1:
            _, weight, tx, ty, tz, m, filename = parsed
            n_m = mul_m(matrix, m)
            sub_t = mat_apply(matrix, (tx, ty, tz))
            new_t = (sub_t[0] + translation[0], sub_t[1] + translation[1], sub_t[2] + translation[2])
            sub = resolve(filename, including_dir)
            if sub is None:
                errors.append(f'  MISSING: {filename} (from {os.path.relpath(path, ROOT)})')
                continue
            for b in bounds_for(sub, n_m, new_t, errors, depth+1):
                if b[0] < minx: minx = b[0]
                if b[1] < miny: miny = b[1]
                if b[2] < minz: minz = b[2]
                if b[3] > maxx: maxx = b[3]
                if b[4] > maxy: maxy = b[4]
                if b[5] > maxz: maxz = b[5]
        elif t in (2,3,4,5):
            _, weight, nums = parsed
            pts = []
            if t == 3:
                pts = [nums[0:3], nums[3:6]]
            else:
                # type 2/4/5: ambiguous; use one point per full triple
                n = len(nums) // 3
                for i in range(n):
                    pts.append(nums[i*3:(i+1)*3])
            for p in pts:
                add_point(mat_apply(matrix, p, translation))
        else:
            errors.append(f'  SKIP type {t} ({os.path.relpath(path, ROOT)}): {parsed}')
    if minx == float('inf'):
        return []
    return [(minx, miny, minz, maxx, maxy, maxz)]

def bounds_of_part(filename, matrix=None, translation=(0,0,0), errors=None):
    fn = filename.replace('\\', '/')
    path = resolve(fn, ROOT)
    if path is None:
        errors = errors or []
        errors.append(f'MISSING PART: {fn}')
        return None
    res = bounds_for(path, matrix, translation, errors)
    if not res: return None
    return res[0]

def leaf_refs(filename):
    """Walk the tree; return list of leaf files (non-type-1 resolve-able) + all refs."""
    fn = filename.replace('\\', '/')
    path = resolve(fn, ROOT)
    if path is None:
        return None, [f'MISSING PART: {fn}']
    refs = []
    def walk(p, seen):
        text = open(p, 'r', errors='replace').read()
        including_dir = os.path.dirname(p)
        for parsed in parse_lines(text):
            t = parsed[0]
            if t == 1:
                _, weight, tx, ty, tz, m, filename2 = parsed
                sub = resolve(filename2, including_dir)
                if sub is None:
                    refs.append(('MISSING', filename2))
                    continue
                rel = os.path.relpath(sub, ROOT)
                refs.append((weight, rel))
                # only recurse into parts/, not primitives, for leaf listing
                if '/p/' not in ('/' + rel) and not rel.startswith('p/'):
                    walk(sub, seen)
            elif t in (2,3,4,5):
                continue
            else:
                pass
    walk(path, set())
    return path, refs

if __name__ == '__main__':
    errors = []
    target = sys.argv[1] if len(sys.argv) > 1 else '3003.dat'
    b = bounds_of_part(target, errors=errors)
    print(target, '->', b)
    for e in errors: print(e)
