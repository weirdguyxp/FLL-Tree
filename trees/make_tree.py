"""Generate a 2-inch (50.8 mm) Amazon kapok (Ceiba pentandra) tree STL.

Pure Python, no dependencies. Run:  python make_tree.py
Designed to print upright with NO supports: every downward-facing surface
is 45 degrees or steeper.
"""
import math, random, struct, os

random.seed(7)
TARGET_HEIGHT = 50.8  # mm (2 inches)
TAU = 2 * math.pi

# ---------- vector helpers ----------
def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def mul(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(a):
    l = math.sqrt(dot(a, a)) or 1.0
    return (a[0]/l, a[1]/l, a[2]/l)

shells = []  # each shell: list of triangles (v0, v1, v2)

def loft(rings, cap_start=True, cap_end=True):
    """Join rings (same vertex count) into a closed tube; fan-cap the ends."""
    tris = []
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            tris.append((a[j], a[k], b[k]))
            tris.append((a[j], b[k], b[j]))
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        c = mul(ring[0], 0)
        for p in ring: c = add(c, p)
        c = mul(c, 1.0 / n)
        for j in range(n):
            k = (j + 1) % n
            tris.append((c, ring[k], ring[j]) if rev else (c, ring[j], ring[k]))
    # make winding outward (positive signed volume)
    vol = sum(dot(t[0], cross(t[1], t[2])) for t in tris)
    if vol < 0:
        tris = [(t[0], t[2], t[1]) for t in tris]
    shells.append(tris)

def circle_ring(center, axis, radius_fn, n=48):
    axis = norm(axis)
    ref = (0, 0, 1) if abs(axis[2]) < 0.9 else (1, 0, 0)
    u = norm(cross(axis, ref)); v = cross(axis, u)
    ring = []
    for j in range(n):
        th = TAU * j / n
        r = radius_fn(th)
        ring.append(add(center, add(mul(u, r*math.cos(th)), mul(v, r*math.sin(th)))))
    return ring

def tube(points, radii, n=32, texture=0.0):
    rings = []
    for i, (p, r) in enumerate(zip(points, radii)):
        a = sub(points[min(i+1, len(points)-1)], points[max(i-1, 0)])
        rings.append(circle_ring(p, a, lambda th, r=r, i=i: r*(1+texture*math.sin(9*th)), n))
    loft(rings)

# ---------- 1. display base ----------
base_profile = [(0.0, 13.2), (0.0, 14.0), (1.6, 14.0), (2.4, 13.2)]
rings = [[(r*math.cos(TAU*j/96), r*math.sin(TAU*j/96), z) for j in range(96)] for z, r in base_profile]
loft(rings)
BASE_TOP = 2.4

# ---------- 2. trunk with flared foot and bark ridges ----------
TRUNK_TOP = 33.0
pts, rad = [], []
steps = 40
for i in range(steps + 1):
    z = 1.2 + (TRUNK_TOP - 1.2) * i / steps
    sway = 0.6 * math.sin(z / 9.0)
    pts.append((sway, 0.3 * math.sin(z / 6.0), z))
    rad.append(1.7 + 0.7*(1 - z/TRUNK_TOP) + 2.6*math.exp(-(z - 1.2)/2.8))
tube(pts, rad, n=40, texture=0.05)

# ---------- 3. buttress roots (the kapok's famous fins) ----------
N_FINS = 6
for f in range(N_FINS):
    phi = TAU * f / N_FINS + random.uniform(-0.2, 0.2)
    d = (math.cos(phi), math.sin(phi), 0.0)
    side = (-d[1], d[0], 0.0)
    reach = random.uniform(9.0, 10.8)
    peak = random.uniform(10.0, 13.5)
    rings = []
    m = 24
    for i in range(m + 1):
        s = i / m
        r = 1.0 + (reach - 1.0) * s
        ztop = BASE_TOP - 0.3 + peak * (1 - s) ** 1.9
        half = 0.95 - 0.35 * s  # fin is ~1.9 mm thick at the trunk, ~1.2 at tip
        bend = 0.8 * math.sin(s * math.pi) * (1 if f % 2 else -1)  # slight wave
        c = add(mul(d, r), mul(side, bend))
        z0 = 1.0
        rings.append([add(c, add(mul(side, -half), (0, 0, z0))),
                      add(c, add(mul(side, half), (0, 0, z0))),
                      add(c, add(mul(side, half), (0, 0, ztop))),
                      add(c, add(mul(side, -half), (0, 0, ztop)))])
    loft(rings)

# ---------- 4. branches: main limbs fork into twigs (all >= 45 deg) ----------
def bezier_tube(a, ctrl, b, r0, r1, n=18):
    bp, br = [], []
    for i in range(13):
        t = i / 12
        bp.append(add(add(mul(a, (1-t)**2), mul(ctrl, 2*t*(1-t))), mul(b, t*t)))
        br.append(r0 + (r1 - r0) * t)
    tube(bp, br, n=n)

canopy = []  # blobs: (x, y, zc, R)
N_BR = 6
for b in range(N_BR):
    phi = TAU * b / N_BR + random.uniform(-0.15, 0.15)
    d = (math.cos(phi), math.sin(phi), 0.0)
    start = (0.0, 0.0, TRUNK_TOP - 6.0 + random.uniform(0, 2.5))
    out = random.uniform(7.0, 8.5)
    fork = add(start, add(mul(d, out), (0, 0, out * 1.15)))
    bezier_tube(start, add(start, add(mul(d, 1.5), (0, 0, 4))), fork, 1.5, 1.15)
    for side in (-0.5, 0.5):
        p2 = phi + side + random.uniform(-0.1, 0.1)
        d2 = (math.cos(p2), math.sin(p2), 0.0)
        o2 = random.uniform(4.5, 6.0)
        tip = add(fork, add(mul(d2, o2), (0, 0, o2 * 1.1)))
        bezier_tube(fork, add(fork, add(mul(d2, o2 * 0.3), (0, 0, o2 * 0.7))), tip, 1.15, 0.85, n=14)
        canopy.append((tip[0], tip[1], tip[2] + 2.5, random.uniform(4.2, 5.0)))
    canopy.append((fork[0], fork[1], fork[2] + 3.0, 4.5))

def inside(px, py, pz, c, margin=0.8):
    x, y, zc, R = c
    dd = math.hypot(px - x, py - y) + margin
    if pz <= zc:
        return dd <= pz - (zc - R)
    q = (pz - zc) / (0.75 * R)
    return q < 1 and dd <= R * math.sqrt(1 - q*q)

# filler clumps: only kept if their lowest point sits inside an existing clump,
# so the canopy grows upward/outward at 45 deg and never needs support
canopy.append((0.0, 0.0, TRUNK_TOP + 5.0, 6.0))
tries = 0
while len(canopy) < 34 and tries < 5000:
    tries += 1
    rr = random.uniform(0, 15.5); th = random.uniform(0, TAU)
    R = random.uniform(3.2, 4.6)
    zc = TRUNK_TOP + 11.5 - 0.035 * rr * rr + random.uniform(-1.5, 1.0) - R * 0.4
    x, y = rr * math.cos(th), rr * math.sin(th)
    if any(math.hypot(x - c[0], y - c[1]) < 2.6 and abs(zc - c[2]) < 2.5 for c in canopy):
        continue  # too close to an existing clump
    if any(inside(x, y, zc - R, c) for c in canopy):
        canopy.append((x, y, zc, R))

# ---------- 5. canopy clumps: 45 deg cone underneath, lumpy dome on top ----------
def blob(x, y, zc, R, n=40):
    ph = random.uniform(0, TAU)
    lobes = random.choice([4, 5, 6])
    rings = []
    for i in range(1, 7):
        h = R * i / 6
        rings.append(circle_ring((x, y, zc - R + h), (0, 0, 1), lambda th, h=h: h, n))
    for i in range(1, 12):
        a = (math.pi / 2) * i / 12
        def rf(th, a=a):
            bump = 1 + 0.12 * math.sin(lobes*th + ph) * math.cos(a) + 0.05 * math.sin(3*lobes*th + 3*a)
            return R * math.cos(a) * bump
        rings.append(circle_ring((x, y, zc + 0.8 * R * math.sin(a)), (0, 0, 1), rf, n))
    loft(rings)

for c in canopy:
    blob(*c)

# ---------- scale to exactly 2 inches tall & write binary STL ----------
allv = [v for s in shells for t in s for v in t]
zmin = min(v[2] for v in allv); zmax = max(v[2] for v in allv)
k = TARGET_HEIGHT / (zmax - zmin)
tris = [tuple((v[0]*k, v[1]*k, (v[2]-zmin)*k) for v in t) for s in shells for t in s]

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amazon_kapok_tree_2in.stl")
with open(out, "wb") as fh:
    fh.write(b"Amazon kapok tree - FLL BioGlow".ljust(80, b" "))
    fh.write(struct.pack("<I", len(tris)))
    for t in tris:
        nrm = norm(cross(sub(t[1], t[0]), sub(t[2], t[0])))
        fh.write(struct.pack("<12fH", *nrm, *t[0], *t[1], *t[2], 0))

xs = [v[0] for t in tris for v in t]; ys = [v[1] for t in tris for v in t]
print(f"wrote {out}")
print(f"triangles: {len(tris)}  shells: {len(shells)}  scale factor: {k:.3f}")
print(f"size: X {max(xs)-min(xs):.1f} mm  Y {max(ys)-min(ys):.1f} mm  Z {TARGET_HEIGHT:.1f} mm")
