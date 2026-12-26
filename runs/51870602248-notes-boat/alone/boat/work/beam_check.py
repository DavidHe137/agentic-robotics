import sys
# manual vertex bbox for 32524.dat
def cols(m): return [(m[0],m[1],m[2]),(m[3],m[4],m[5]),(m[6],m[7],m[8])]
def tf(pt, pos, m):
    c = cols(m)
    x = c[0][0]*pt[0]+c[1][0]*pt[1]+c[2][0]*pt[2]+pos[0]
    y = c[0][1]*pt[0]+c[1][1]*pt[1]+c[2][1]*pt[2]+pos[1]
    z = c[0][2]*pt[0]+c[1][2]*pt[1]+c[2][2]*pt[2]+pos[2]
    return (x,y,z)
verts = []
# faces: 4-4ring8 (radius 9 in x-z), 4-4cyli (cylinder x-z, height y), 2-4edge (circle radius 1 in x-z), 2-4cyli (radius .9239+), rect2p (±1 quad), 4-4cyli caps
# Just collect extremes directly from known semantics: print key sub-geom bounds
import math
def pts_geom(fname, pos, m):
    # returns list of vertices for given primitive name
    if fname == '2-4edge.dat':
        # circle radius 1 in x-z plane at y=0
        pts = [(math.cos(t),0,math.sin(t)) for t in [i*math.pi/4 for i in range(8)]]
        pts2 = [(math.cos(t),0,math.sin(t)) for t in [i*math.pi/8 for i in range(16)]]
        return [tf(p,pos,m) for p in pts2]
    if fname == '2-4cyli.dat':
        # cylinder: points on ring radius ~.9239 at y=1 and y=0.3827? vertices listed: (x,y,z) with y in {0.3827,0,1}?
        # 2-4cyli: ring in x-z at y=0, height y from 0 to 1 (trapezoid); vertices y=1 (top) and y=0 (bottom)
        # from file: 4 16 .9239 1 .3827 .9239 0 .3827 1 0 0 1 1 0 ...
        # each quad: two y=1 ring points, two y=0 ring points
        pts = []
        # simplified: radius 1 circle, y in [0,1]
        for i in range(16):
            t = i*math.pi/8
            pts.append(tf((math.cos(t),1,math.sin(t)),pos,m))
            pts.append(tf((math.cos(t),0,math.sin(t)),pos,m))
        return pts
    if fname == 'rect2p.dat':
        quad = [(-1,0,1),(-1,0,-1),(1,0,-1),(1,0,1)]
        return [tf(p,pos,m) for p in quad]
    if fname == '4-4cyli.dat':
        # 4-4cyli: cylinder ring radius 9 in x-z, y from 0 to 1? let's just sample
        pts = []
        for i in range(16):
            t = i*math.pi/8
            pts.append(tf((math.cos(t)*9,0,math.sin(t)*9),pos,m))
            pts.append(tf((math.cos(t)*9,1,math.sin(t)*9),pos,m))
        return pts
    if fname == '4-4ring8.dat':
        pts = [(math.cos(t)*9,0,math.sin(t)*9) for t in [i*math.pi/8 for i in range(16)]]
        return [tf(p,pos,m) for p in pts]
    if fname == 'peghole.dat':
        return []  # small hole, ignore for bbox (inside)
    if fname == 'npeghol2.dat':
        # npeghol2: technic peghole with extensions; spans x in [-1,1], y in [0,1]?, z in [-1,1]
        pts = []
        for i in range(8):
            t = i*math.pi/4
            pts.append(tf((math.cos(t),0,math.sin(t)),pos,m))
            pts.append(tf((math.cos(t),1,math.sin(t)),pos,m))
        return pts
    if fname == 'beamhole.dat':
        return []  # handled manually
    return []
import os
seen = {}
def parse_beam(fname, pos, m, depth):
    path = 'ldraw/parts/' + fname
    tris = []
    if depth > 5: return tris
    tok_lines = open(path).read().splitlines()
    for ln in tok_lines:
        ln = ln.strip()
        if not ln or ln[0] == '0': continue
        tok = ln.split()
        if tok[0] == '1':
            color = tok[1]
            x = float(tok[2]); y = float(tok[3]); z = float(tok[4])
            mm = [float(v) for v in tok[5:14]]
            sub = tok[14].replace('\\','/')
            subpts = parse_file(sub, (x,y,z), mm, depth+1)
            tris.extend(subpts)
        else:
            # geometry at this level
            pass
    return tris
def parse_file(fname, pos, m, depth):
    # transform local geometry vertices by pos,m
    path = 'ldraw/p/' + fname
    if not os.path.exists(path):
        path = 'ldraw/parts/' + fname
        if not os.path.exists(path): return []
    tris = []
    tok_lines = open(path).read().splitlines()
    for ln in tok_lines:
        ln = ln.strip()
        if not ln or ln[0] == '0': continue
        tok = ln.split()
        t = int(tok[0])
        if t == 4 or t == 5:
            pts = [ (float(tok[2+3*i]),float(tok[2+3*i+1]),float(tok[2+3*i+2])) for i in range(4) ]
            tris.extend([tf(p,pos,m) for p in pts])
        elif t == 2 or t == 3:
            pts = [ (float(tok[2+3*i]),float(tok[2+3*i+1]),float(tok[2+3*i+2])) for i in range((len(tok)-2)//3) ]
            tris.extend([tf(p,pos,m) for p in pts])
        elif t == 1:
            # recurse
            color = tok[1]
            x = float(tok[2]); y = float(tok[3]); z = float(tok[4])
            mm = [float(v) for v in tok[5:14]]
            sub = tok[14].replace('\\','/')
            c = cols(mm)
            newpos = tf((0,0,0),(x,y,z),mm)
            newcols = [ (c[0][0]*m[0]+c[1][0]*m[3]+c[2][0]*m[6], 0,0) for c in []]  # messy; do full compose
            # compose matrix: world = m * sub_local; then pos_world = pos_sub + newcol*sub
            # world = m_compose(mm) applied to local sub-geometry, then offset by (pos + m applied?) 
            # simpler: local sub points -> transform by (pos,mm) -> then transform by (pos_outer, m)
            subpos = tf((0,0,0),(x,y,z),mm)
            # compose cols
            outer_cols = cols(m)
            new_cols = [[outer_cols[0][0]*mm[0]+outer_cols[1][0]*mm[3]+outer_cols[2][0]*mm[6],
                         outer_cols[0][1]*mm[0]+outer_cols[1][1]*mm[3]+outer_cols[2][1]*mm[6],
                         outer_cols[0][2]*mm[0]+outer_cols[1][2]*mm[3]+outer_cols[2][2]*mm[6]],
                        [outer_cols[0][0]*mm[1]+outer_cols[1][0]*mm[4]+outer_cols[2][0]*mm[7],
                         outer_cols[0][1]*mm[1]+outer_cols[1][1]*mm[4]+outer_cols[2][1]*mm[7],
                         outer_cols[0][2]*mm[1]+outer_cols[1][2]*mm[4]+outer_cols[2][2]*mm[7]],
                        [outer_cols[0][0]*mm[2]+outer_cols[1][0]*mm[5]+outer_cols[2][0]*mm[8],
                         outer_cols[0][1]*mm[2]+outer_cols[1][1]*mm[5]+outer_cols[2][1]*mm[8],
                         outer_cols[0][2]*mm[2]+outer_cols[1][2]*mm[5]+outer_cols[2][2]*mm[8]]]
            newpos = (outer_cols[0][0]*x+outer_cols[1][0]*y+outer_cols[2][0]*z+pos[0],
                      outer_cols[0][1]*x+outer_cols[1][1]*y+outer_cols[2][1]*z+pos[1],
                      outer_cols[0][2]*x+outer_cols[1][2]*y+outer_cols[2][2]*z+pos[2])
            # hmm wait: sub points are in sub's local frame; the reference transform is pos_local,mm; world = pos_outer_part? 
            # Actually in the ORIGINAL file, pos=(0,0,0), m=(1,0,0,...) for the parts; the part-level transform is applied at the top.
            # For simplicity treat this as: total = outer_cols composed; newpos as computed by applying outer transform to (x,y,z) then adding... 
            # The correct LDraw composition: total_world = M_outer applied to (sub_geom) where sub_geom = M_local applied to sub_local_geom + (x,y,z)
            # = M_outer(M_local + t_local) = M_outer*M_local applied to sub_local_geom + M_outer(t_local)
            newpos = (outer_cols[0][0]*x+outer_cols[1][0]*y+outer_cols[2][0]*z + pos[0],
                      outer_cols[0][1]*x+outer_cols[1][1]*y+outer_cols[2][1]*z + pos[1],
                      outer_cols[0][2]*x+outer_cols[1][2]*y+outer_cols[2][2]*z + pos[2])
            subpath = 'ldraw/parts/' + sub if os.path.exists('ldraw/parts/' + sub) else 'ldraw/p/' + sub
            if os.path.exists(subpath):
                subverts = parse_file(sub, newpos, new_cols2(new_cols), 0) if False else []
                # simpler: recursively parse with composed transform via helper
                subverts = []
                # compose: world = newpos + new_cols[i] applied to local vertex
                pass
            tris.extend(subverts)
    return tris

# simpler: reuse bbox.py by importing it
import importlib.util
spec = importlib.util.spec_from_file_location("bbox", "work/bbox.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
tris = mod.parse_file('ldraw/parts/32524.dat')
bb = mod.bbox(tris)
print("bbox:", bb)
print("dx,dy,dz:", bb[1]-bb[0], bb[3]-bb[2], bb[5]-bb[4])
