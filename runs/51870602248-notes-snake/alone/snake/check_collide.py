import math

HEADINGS = [0.0, 12.0, 20.0, 14.0, 2.0, -10.0, -16.0]
Ts = [(59.52,10.00,3.83),(41.82,10.00,5.69),(23.98,10.00,10.80),(3.88,10.00,16.95),
      (-17.89,10.00,20.01),(-39.81,10.00,18.47),(-60.30,10.00,13.75)]
# use exact values from the script for precision
N=7
thetas=[math.radians(h) for h in HEADINGS]
cs=[math.cos(t) for t in thetas]; ss=[math.sin(t) for t in thetas]
Hs=[]
for j in range(N-1):
    c,s=cs[j],ss[j]
    Hs.append((Ts[j][0]-10.0*(c+s), Ts[j][2]+10.0*(s-c)))

def poly(j, lx, ly, lz):
    # brick-local point -> global (x,z)  (gy=lz+10.0, height level)
    c,s=cs[j],ss[j]
    return (c*lx - s*ly + Ts[j][0], -s*lx - c*ly + Ts[j][2])

def brick_corners(j):
    pts=[]
    for lx in (-20.0,20.0):
        for ly in (0.0,24.0):
            pts.append(poly(j,lx,ly,0.0))
    # keep as quad in consistent order
    return [poly(j,-20,0,0), poly(j,20,0,0), poly(j,20,24,0), poly(j,-20,24,0)]

def area(pts):
    a=0
    for i in range(len(pts)):
        x1,z1=pts[i]; x2,z2=pts[(i+1)%len(pts)]
        a+=x1*z2-x2*z1
    return a/2.0

def clip_polygons_intersection_area(P, Q):
    # Sutherland-Hodgman clip P by each edge of Q (convex)
    if area(Q)<0: Q=Q[::-1]
    R=P[:]
    def clip(R,Q):
        out=[]
        n=len(Q)
        for i in range(n):
            vx,vz=Q[i]; wx,wz=Q[(i+1)%n]
            # inside test: left side of edge (CCW polygon)
            def inside(p):
                dx=wx-vx; dz=wz-vz
                cross=(p[0]-vx)*dz - (p[1]-vz)*dx
                return cross>=-1e-9
            pts=R[:]
            for k in range(len(pts)):
                a=pts[k]; b=pts[(k+1)%len(pts)]
                ain=inside(a); bin=inside(b)
                if ain: out.append(a)
                if ain!=bin:
                    # intersection of segment a->b with edge line
                    dx=wx-vx; dz=wz-vz
                    adx=b[0]-a[0]; adz=b[1]-a[1]
                    # solve a + t*(b-a) with cross(edge, point-v)=0
                    # cross = (a.x+t*adx - v.x)*dz - (a.z+t*adz - v.z)*dx = 0
                    num=(vx-a[0])*dz + (vz-a[1])*dx
                    den=adx*dz - adz*dx
                    t=num/den if abs(den)>1e-12 else 0
                    t=max(0,min(1,t))
                    out.append((a[0]+t*adx, a[1]+t*adz))
            R=out; out=[]
        return R
    out=clip(R,Q)
    a=area(out)
    return abs(a)

# footprints
foot=[brick_corners(j) for j in range(N)]
print("Footprint areas:", [f"{area(f):.1f}" for f in foot])
print()
print("Pairwise footprint overlap areas (mm^2):")
for i in range(N):
    for j in range(i+1,N):
        a=clip_polygons_intersection_area(foot[i],foot[j])
        if a>0.5:
            print(f"  bricks {i}&{j}: {a:.2f}")
print()
print("(no pairs listed above = no overlaps)")
# anti-stud quads (local x=+/-10 area, across y in [-4,0], approx width 3 in across)
def anti_stud_footprint(j, side):
    # anti-stud: local x in [side*10-3, side*10+3], local y in [-4,0]
    pts=[poly(j,side*10-3,-4,0), poly(j,side*10+3,-4,0), poly(j,side*10+3,0,0), poly(j,side*10-3,0,0)]
    return pts
print()
print("Anti-stud vs other bricks:")
for j in range(N):
    for side in (1,-1):
        ap=anti_stud_footprint(j,side)
        for k in range(N):
            if k==j: continue
            a=clip_polygons_intersection_area(ap,foot[k])
            if a>0.5:
                print(f"  brick {j} anti-stud({side}) x brick {k}: {a:.2f}")
print()
print("Anti-stud vs axles (axle radius 2mm):")
for j in range(N):
    for side in (1,-1):
        ax=Ts[j][0]+cs[j]*side*10 - ss[j]*(-2)  # center of anti-stud across at y=-2
        az=Ts[j][2] - ss[j]*side*10 - cs[j]*(-2)
        for hg in range(N-1):
            hx,hz=Hs[hg]
            d=math.hypot(hx-ax,hz-az)
            if d<6.0:
                print(f"  brick {j} anti-stud({side}) at ({ax:.1f},{az:.1f}) vs axle {hg} at ({hx:.1f},{hz:.1f}): d={d:.2f}")
