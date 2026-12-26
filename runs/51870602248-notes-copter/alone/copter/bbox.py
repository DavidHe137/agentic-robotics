#!/usr/bin/env python3
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import Parser

def bbox(lib_dir):
    p = Parser()
    names = sys.argv[1:]
    for name in names:
        try:
            polys = p.load(name + '.dat', lib_dir)
        except Exception as e:
            print(f'{name}: ERROR {e}')
            continue
        xs, ys, zs = [], [], []
        colors = set()
        for pts, c in polys:
            colors.add(c)
            for (x,y,z) in pts:
                xs.append(x); ys.append(y); zs.append(z)
        npoly = sum(1 for pts,c in polys)
        line_count = sum(1 for pts,c in polys if len(pts)==2)
        print(f'{name:14s} tris-groups:{npoly} lines:{line_count} colors:{sorted(colors)}')
        print(f'   x:[{min(xs):.1f},{max(xs):.1f}]  y:[{min(ys):.1f},{max(ys):.1f}]  z:[{min(zs):.1f},{max(zs):.1f}]  (w={max(xs)-min(xs):.1f} d={max(zs)-min(zs):.1f} h={max(ys)-min(ys):.1f})')

if __name__ == '__main__':
    lib = 'ldraw/parts'
    bbox(lib)
