import math

N_BRICKS = 7          # 1 head + 6 body segments
HEADINGS = [0.0, 12.0, 20.0, 14.0, 2.0, -10.0, -16.0]   # degrees
COLOR = 16            # Dark Green
BRICK_DAT = "32000.dat"   # Technic Brick 1 x 2 with Holes
AXLE_DAT = "3704.dat"     # Technic Axle 2 (40 mm)

def rot_y(deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return c, s

# Chain the bricks: brick 0 at t0 = (x0, 10, z0), all y = 10 (bottom face at y=0)
# Mapping: local x -> snake long axis, local y -> global -z (across), local z -> global +y (vertical)
# Global = R_y(theta) * C * local  + t, where C is the base rotation:
# C: (x,y,z) -> (x, z, -y)   (i.e. local z (hole axis) -> global y; local y (across) -> global -z)
# R_y(theta): (x,y,z) -> (c*x + s*z, y, -s*x + c*z)
# brick-local hole centers: (+10, 10, 0) = hinge/head-of-rear, (-10, 10, 0) = hinge/rear

Ts = [None] * N_BRICKS
thetas = []
cs, ss = [], []
for i in range(N_BRICKS):
    thetas.append(math.radians(HEADINGS[i]))
    cs.append(math.cos(thetas[i]))
    ss.append(math.sin(thetas[i]))

Ts[0] = [0.0, 10.0, 0.0]
for j in range(N_BRICKS - 1):
    c, s = cs[j], ss[j]
    hj_x = Ts[j][0] - 10.0 * (c + s)
    hj_z = Ts[j][2] + 10.0 * (s - c)
    c2, s2 = cs[j+1], ss[j+1]
    Ts[j+1] = [hj_x - 10.0 * (c2 - s2), 10.0, hj_z + 10.0 * (s2 + c2)]

# Center so the bounding box of all bricks (approx: corners) is centered on x=0, z=0
minx, maxx, minz, maxz = 1e9, -1e9, 1e9, -1e9
for j in range(N_BRICKS):
    c, s = cs[j], ss[j]
    t = Ts[j]
    # sample corners (local x, y across, z vertical) -> global
    for lx in (-20.0, 20.0):
        for ly in (0.0, 24.0):
            for lz in (-10.0, 10.0):
                # C: (lx, ly, lz) -> (lx, lz, -ly)
                ox, oy, oz = lx, lz, -ly
                gx = c * ox + s * oz + t[0]
                gy = oy + t[1]
                gz = -s * ox + c * oz + t[2]
                minx = min(minx, gx); maxx = max(maxx, gx)
                minz = min(minz, gz); maxz = max(maxz, gz)

cx = (minx + maxx) / 2.0
cz = (minz + maxz) / 2.0
print(f"bbox x:[{minx:.1f},{maxx:.1f}] z:[{minz:.1f},{maxz:.1f}] center=({cx:.1f},{cz:.1f})")
for j in range(N_BRICKS):
    Ts[j][0] -= cx
    Ts[j][2] -= cz

print()
print("Seg  heading   (tx, ty, tz)")
for j in range(N_BRICKS):
    print(f"  {j}  {HEADINGS[j]:+6.1f}  ({Ts[j][0]:7.2f}, {Ts[j][1]:.2f}, {Ts[j][2]:7.2f})")

# Hinges (axle positions)
print()
print("Hinges:")
for j in range(N_BRICKS - 1):
    c, s = cs[j], ss[j]
    hj_x = Ts[j][0] - 10.0 * (c + s)
    hj_z = Ts[j][2] + 10.0 * (s - c)
    print(f"  hinge {j}: ({hj_x:7.2f}, y-center, {hj_z:7.2f})")

# Sanity: hinge positions must also be reached from brick j+1's frame
print()
print("Check chain:")
for j in range(N_BRICKS - 1):
    c, s = cs[j], ss[j]
    hj_x = Ts[j][0] - 10.0 * (c + s)
    hj_z = Ts[j][2] + 10.0 * (s - c)
    c2, s2 = cs[j+1], ss[j+1]
    hj_x2 = Ts[j+1][0] + 10.0 * (c2 - s2)
    hj_z2 = Ts[j+1][2] - 10.0 * (s2 + c2)
    print(f"  hinge {j}: from j=({hj_x:.2f},{hj_z:.2f}) from j+1=({hj_x2:.2f},{hj_z2:.2f}) d={math.hypot(hj_x-hj_x2,hj_z-hj_z2):.4f}")
