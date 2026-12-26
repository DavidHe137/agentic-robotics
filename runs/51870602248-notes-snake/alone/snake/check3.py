import math
from check2 import inter_area, signed_area

HEADINGS = [0.0, 12.0, 20.0, 14.0, 2.0, -10.0, -16.0]
Ts = [(59.52,10.00,3.83),(41.82,10.00,5.69),(23.98,10.00,10.80),(3.88,10.00,16.95),
      (-17.89,10.00,20.01),(-39.81,10.00,18.47),(-60.30,10.00,13.75)]
N=7
thetas=[math.radians(h) for h in HEADINGS]
cs=[math.cos(t) for t in thetas]; ss=[math.sin(t) for t in thetas]
Hs=[]
for j in range(N-1):
    c,s=cs[j],ss[j]
    Hs.append((Ts[j][0]-10.0*(c+s), Ts[j][2]+10.0*(s-c)))

def poly(j, lx, ly):
    c,s=cs[j],ss[j]
    return (c*lx - s*ly + Ts[j][0], -s*lx - c*ly + Ts[j][2])

foot=[]
for j in range(N):
    foot.append([poly(j,-20,0), poly(j,20,0), poly(j,20,24), poly(j,-20,24)])

print("Footprint areas:", [f"{abs(signed_area(f)):.1f}" for f in foot])
print()
print("Pairwise brick footprint overlap (mm^2):")
any_overlap=False
for i in range(N):
    for j in range(i+1,N):
        a=inter_area(foot[i],foot[j])
        if a>0.01:
            print(f"  bricks {i}&{j}: {a:.2f}")
            any_overlap=True
if not any_overlap: print("  NONE")
print()
print("Anti-stud extent vs other bricks (mm^2):")
for j in range(N):
    for side in (1,-1):
        ap=[poly(j,side*10-3,-4), poly(j,side*10+3,-4), poly(j,side*10+3,0), poly(j,side*10-3,0)]
        for k in range(N):
            if k==j: continue
            a=inter_area(ap,foot[k])
            if a>0.01: print(f"  brick {j} anti-stud({side:+d}) x brick {k}: {a:.2f}")
print("(none listed above)")
print()
print("Axle vs brick footprints:")
# axle is a cylinder radius ~2 (Technic axle 4mm). Check footprint distance from axle center to... axle center should be inside both bricks' footprints (by design!)
for j in range(N-1):
    hx,hz=Hs[j]
    # check axle is inside both brick footprints
    for k in (j, j+1):
        f=foot[k]
        c=(sum(p[0] for p in f)/4, sum(p[1] for p in f)/4)
        # inside test via polygon check
        from check2 import clip_poly
        r=clip_poly([(hx-0.01,hz),(hx+0.01,hz),(hx,hz+0.01),(hx,hz-0.01)], f)
        print(f"  axle {j} vs brick {k}: axle inside footprint? {len(r)>0}")
