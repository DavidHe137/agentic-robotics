import math

def signed_area(P):
    a=0.0
    for i in range(len(P)):
        x1,z1=P[i]; x2,z2=P[(i+1)%len(P)]
        a += x1*z2 - x2*z1
    return a/2.0

def clip_poly(P, Q):
    # P,Q convex; returns list of points (intersection) or []
    if signed_area(Q) < 0: Q = Q[::-1]
    if signed_area(P) < 0: P = P[::-1]
    out = list(P)
    m = len(Q)
    for i in range(m):
        if not out: return []
        v = Q[i]; w = Q[(i+1) % m]
        ex, ez = w[0]-v[0], w[1]-v[1]
        new = []
        n = len(out)
        for k in range(n):
            a = out[k]; b = out[(k+1) % n]
            cross_a = ex*(a[1]-v[1]) - ez*(a[0]-v[0])   # cross(edge, a-v), z-x order?
            cross_b = ex*(b[1]-v[1]) - ez*(b[0]-v[0])
            ain = cross_a >= -1e-9
            bin = cross_b >= -1e-9
            if ain: new.append(a)
            if ain != bin:
                # intersection of segment a-b with line through v,w (inside test line)
                # cross(edge, (a + t*(b-a)) - v) = 0
                adx, adz = b[0]-a[0], b[1]-a[1]
                num = ex*(v[1]-a[1]) - ez*(v[0]-a[0])
                den = ex*adz - ez*adx
                t = num/den if abs(den) > 1e-12 else 0.0
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                new.append((a[0]+t*adx, a[1]+t*adz))
        out = new
    if len(out) < 3: return []
    return out

def inter_area(P, Q):
    R = clip_poly(P, Q)
    if len(R) < 3: return 0.0
    return abs(signed_area(R))

# sanity tests
P=[(0,0),(40,0),(40,24),(0,24)]
print("identical:", inter_area(P,P))     # expect 960
print("half:", inter_area(P,[(20,0),(60,0),(60,24),(20,24)]))  # expect 480
print("none:", inter_area(P,[(50,0),(90,0),(90,24),(50,24)]))  # expect 0
print("overlap shifted:", inter_area(P,[(30,0),(70,0),(70,24),(30,24)]))  # expect 240
print("rotated 90:", inter_area(P,[(20,0),(26,0),(26,39),(20,39)]))  # x 20-26, z 0-24 -> 6*24 not exactly 144? P covers z0-24 x0-40; Q covers x20-26 z0-39 => 6*24=144
