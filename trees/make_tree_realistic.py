"""Generate a more realistic 2-inch (50.8 mm) Amazon kapok tree STL.

Pure Python, no dependencies. Run:  python make_tree_realistic.py [seed]
This one favours realism over printability: the wide, near-horizontal limbs
and leaf clumps NEED SUPPORTS (tree supports recommended).
"""
import math, random, struct, os, sys

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 24
random.seed(SEED)
TARGET_HEIGHT = 50.8  # mm (2 inches)
TAU = 2 * math.pi

# ---------- vector helpers ----------
def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def mul(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def length(a): return math.sqrt(dot(a, a))
def norm(a):
    l = length(a) or 1.0
    return (a[0]/l, a[1]/l, a[2]/l)
def rotate(v, axis, ang):  # Rodrigues
    axis = norm(axis); c, s = math.cos(ang), math.sin(ang)
    return add(add(mul(v, c), mul(cross(axis, v), s)), mul(axis, dot(axis, v) * (1 - c)))

# ---------- smooth 3D value noise ----------
M = 0x7fffffff
def _h(i, j, k):
    n = (i * 73856093 ^ j * 19349663 ^ k * 83492791 ^ SEED * 2654435761) & M
    n = ((n << 13) ^ n) & M
    return ((n * (n * n * 15731 + 789221) + 1376312589) & M) / M
def _s(t): return t * t * (3 - 2 * t)
def vnoise(x, y, z):
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = _s(x - i), _s(y - j), _s(z - k)
    def L(a, b, t): return a + (b - a) * t
    c = [[[_h(i+a, j+b, k+d) for d in (0, 1)] for b in (0, 1)] for a in (0, 1)]
    x00 = L(c[0][0][0], c[1][0][0], fx); x10 = L(c[0][1][0], c[1][1][0], fx)
    x01 = L(c[0][0][1], c[1][0][1], fx); x11 = L(c[0][1][1], c[1][1][1], fx)
    return L(L(x00, x10, fy), L(x01, x11, fy), fz) * 2 - 1
def fbm(p, f=1.0, oct=3):
    s, a, tot = 0.0, 1.0, 0.0
    for _ in range(oct):
        s += a * vnoise(p[0]*f, p[1]*f, p[2]*f); tot += a; a *= 0.5; f *= 2.03
    return s / tot

shells = []

def loft(rings):
    """Join rings into a closed tube, fan-capping both ends; fix winding outward."""
    tris = []
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            tris.append((a[j], a[k], b[k])); tris.append((a[j], b[k], b[j]))
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        c = (0.0, 0.0, 0.0)
        for p in ring: c = add(c, p)
        c = mul(c, 1.0 / n)
        for j in range(n):
            k = (j + 1) % n
            tris.append((c, ring[k], ring[j]) if rev else (c, ring[j], ring[k]))
    if sum(dot(t[0], cross(t[1], t[2])) for t in tris) < 0:
        tris = [(t[0], t[2], t[1]) for t in tris]
    shells.append(tris)

def tube(points, radii, n=16, bark=0.0, bark_f=1.6):
    """Tube along a path using parallel-transported frames (no twisting)."""
    tang = [norm(sub(points[min(i+1, len(points)-1)], points[max(i-1, 0)])) for i in range(len(points))]
    ref = (1, 0, 0) if abs(tang[0][0]) < 0.9 else (0, 1, 0)
    u = norm(cross(tang[0], ref))
    rings = []
    for i, (p, r) in enumerate(zip(points, radii)):
        if i:
            u = norm(sub(u, mul(tang[i], dot(u, tang[i]))))
        v = cross(tang[i], u)
        ring = []
        for j in range(n):
            th = TAU * j / n
            dirv = add(mul(u, math.cos(th)), mul(v, math.sin(th)))
            rr = r
            if bark:
                q = add(p, mul(dirv, r))
                # vertical furrows: stretch noise along the tube axis
                rr *= 1 + bark * fbm((q[0]*bark_f*2.2, q[1]*bark_f*2.2, q[2]*bark_f*0.35), 1.0, 2)
            ring.append(add(p, mul(dirv, rr)))
        rings.append(ring)
    loft(rings)

def blob(c, R, squash=0.6, rough=0.32, n=30, m=16):
    """Noisy, flattened sphere: a clump of leaves."""
    off = (random.uniform(0, 99), random.uniform(0, 99), random.uniform(0, 99))
    rings = []
    for i in range(1, m):
        a = math.pi * i / m - math.pi / 2
        ring = []
        for j in range(n):
            th = TAU * j / n
            d = (math.cos(a)*math.cos(th), math.cos(a)*math.sin(th), math.sin(a))
            rr = R * (1 + rough * fbm(add(mul(d, 1.7), off), 1.0, 3))
            # flatter underside, puffier top - like real canopy clumps
            zs = squash * (0.75 if d[2] < 0 else 1.0)
            ring.append(add(c, (d[0]*rr, d[1]*rr, d[2]*rr*zs)))
        rings.append(ring)
    loft(rings)

def joint(c, R, n=14):
    rings = []
    for i in range(1, 9):
        a = math.pi * i / 9 - math.pi / 2
        rings.append([add(c, (R*math.cos(a)*math.cos(TAU*j/n), R*math.cos(a)*math.sin(TAU*j/n), R*math.sin(a))) for j in range(n)])
    loft(rings)

# ---------- 1. forest-floor base (irregular, slightly uneven) ----------
BASE_R = 16.5
NB = 120
def edge_r(th): return BASE_R * (1 + 0.06 * fbm((math.cos(th)*2, math.sin(th)*2, 3.3), 1.0, 3))
def ground_z(x, y): return 2.2 + 0.45 * fbm((x*0.18, y*0.18, 7.7), 1.0, 3)
rings = [[(edge_r(TAU*j/NB)*math.cos(TAU*j/NB), edge_r(TAU*j/NB)*math.sin(TAU*j/NB), 0.0) for j in range(NB)]]
for f, zf in ((1.0, None), (0.96, None), (0.85, 1), (0.65, 1), (0.45, 1), (0.25, 1), (0.08, 1)):
    ring = []
    for j in range(NB):
        th = TAU * j / NB; r = edge_r(th) * f
        x, y = r*math.cos(th), r*math.sin(th)
        z = 1.5 if (f == 1.0) else ground_z(x, y) * (0.9 if f == 0.96 else 1.0)
        ring.append((x, y, z))
    rings.append(ring)
loft(rings)

# ---------- 2. trunk: slight lean, flared foot, furrowed bark ----------
TRUNK_TOP = 31.0
def trunk_c(z):
    return (0.9 * math.sin(z / 14.0) + 0.012 * z * z / 10, 0.5 * math.sin(z / 9.0 + 1), z)
def trunk_r(z):
    return 1.55 + 0.75 * (1 - z / TRUNK_TOP) + 2.4 * math.exp(-(z - 1.0) / 2.6)
zs = [1.0 + (TRUNK_TOP + 1.5 - 1.0) * i / 90 for i in range(91)]
tube([trunk_c(z) for z in zs], [trunk_r(z) for z in zs], n=44, bark=0.10)

# ---------- 3. buttress roots: sinuous blade-like fins with rounded tops ----------
N_FINS = 7
for f in range(N_FINS):
    phi = TAU * f / N_FINS + random.uniform(-0.25, 0.25)
    reach = random.uniform(8.5, 12.5)
    peak = random.uniform(7.0, 12.0)
    wig = random.uniform(-1, 1)
    rings = []
    m = 30
    for i in range(m + 1):
        s = i / m
        r = 1.2 + (reach - 1.2) * s
        ang = phi + wig * 0.35 * math.sin(s * math.pi * 1.3)  # curving in plan view
        d = (math.cos(ang), math.sin(ang), 0.0); side = (-d[1], d[0], 0.0)
        cx, cy = r * d[0], r * d[1]
        ztop = ground_z(cx, cy) - 0.2 + peak * (1 - s) ** 1.7 + 0.6 * (1 - s)
        z0 = 1.2
        hh = max((ztop - z0) / 2, 0.35); zm = z0 + hh
        half = 0.85 * (1 - s) + 0.35  # thick at trunk, thin at tip
        ring = []
        for j in range(14):
            th = TAU * j / 14
            ring.append(add((cx, cy, zm), add(mul(side, half*math.cos(th)), (0, 0, hh*math.sin(th)))))
        rings.append(ring)
    loft(rings)

# surface roots snaking across the ground between the fins
for k in range(5):
    phi = TAU * k / 5 + 0.4
    pts, rad = [], []
    L = random.uniform(9, 13)
    for i in range(14):
        s = i / 13; r = 2.0 + L * s
        ang = phi + 0.25 * math.sin(s * 5 + k)
        x, y = r * math.cos(ang), r * math.sin(ang)
        pts.append((x, y, ground_z(x, y) - 0.05)); rad.append(0.75 * (1 - s) + 0.3)
    tube(pts, rad, n=10, bark=0.08)

# ---------- 4. branch skeleton: kapok limbs spread wide, then turn up ----------
tips, nodes = [], []
def grow(p, d, L, r, depth):
    pts, rad = [p], [r]
    seg = 7
    for i in range(1, seg + 1):
        # gentle random bends + light-seeking upward pull
        d = norm(add(d, (random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12), 0.015 + 0.025 * (3 - depth))))
        if d[2] < -0.05: d = norm((d[0], d[1], -0.05))
        p = add(p, mul(d, L / seg))
        pts.append(p); rad.append(r * (1 - 0.28 * i / seg))
    r_end = rad[-1]
    tube(pts, [max(x, 0.42) for x in rad], n=max(8, int(10 + 8 * r)), bark=0.06 if r > 0.8 else 0.0)
    nodes.append((p, r_end))
    if r_end > 0.45:  # rounded knuckle hides the step where branches meet
        joint(p, max(r_end, 0.42) * 1.04)
    if depth == 0:
        tips.append((p, d)); return
    kids = random.choice([2, 2, 3])
    az0 = random.uniform(0, TAU)
    for c in range(kids):
        spread = random.uniform(0.35, 0.65)
        side = norm(cross(d, (0, 0, 1))) if abs(d[2]) < 0.95 else (1, 0, 0)
        nd = rotate(rotate(d, side, spread), d, az0 + TAU * c / kids)
        nd = norm(add(nd, (0, 0, 0.05)))
        grow(p, nd, L * random.uniform(0.62, 0.75), r_end * (0.82 if kids == 2 else 0.74), depth - 1)

N_LIMBS = 6
for b in range(N_LIMBS):
    z = TRUNK_TOP - 4.5 + b * 1.0 + random.uniform(-0.5, 0.5)
    phi = TAU * b / N_LIMBS * 1.0 + random.uniform(-0.3, 0.3)
    elev = math.radians(random.uniform(10, 22))
    d = (math.cos(phi)*math.cos(elev), math.sin(phi)*math.cos(elev), math.sin(elev))
    grow(trunk_c(z), d, random.uniform(9.0, 11.0), 1.3, 3)
# leader continuing up the middle
grow(trunk_c(TRUNK_TOP), (0.1, 0.05, 1.0), 5.0, 1.3, 2)

# ---------- 5. foliage: many layered leaf clumps at the twig ends ----------
for (p, d) in tips:
    blob(add(p, (0, 0, 0.7)), random.uniform(3.0, 3.8), squash=random.uniform(0.5, 0.62))
    for _ in range(3):
        q = add(p, (random.uniform(-2.8, 2.8), random.uniform(-2.8, 2.8), random.uniform(-0.4, 1.4)))
        blob(q, random.uniform(2.0, 2.8), squash=0.6)
# a few clumps sprouting along the outer branches fill the gaps
for (p, r) in nodes:
    if r < 0.9 and random.random() < 0.85:
        blob(add(p, (0, 0, 0.9)), random.uniform(2.6, 3.4), squash=0.55)

# ---------- 6. a liana vine climbing the trunk ----------
pts, rad = [], []
for i in range(120):
    z = 2.3 + (TRUNK_TOP - 6) * i / 119
    th = z * 0.42 + 0.8
    c = trunk_c(z); r = trunk_r(z) * 0.93
    pts.append(add(c, (r * math.cos(th), r * math.sin(th), 0))); rad.append(0.55)
tube(pts, rad, n=8)

# ---------- scale to exactly 2 inches tall & write binary STL ----------
allv = [v for s in shells for t in s for v in t]
zmin = min(v[2] for v in allv); zmax = max(v[2] for v in allv)
k = TARGET_HEIGHT / (zmax - zmin)
tris = [tuple((v[0]*k, v[1]*k, (v[2]-zmin)*k) for v in t) for s in shells for t in s]

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amazon_kapok_tree_realistic_2in.stl")
with open(out, "wb") as fh:
    fh.write(b"Amazon kapok tree (realistic) - FLL BioGlow".ljust(80, b" "))
    fh.write(struct.pack("<I", len(tris)))
    for t in tris:
        nrm = norm(cross(sub(t[1], t[0]), sub(t[2], t[0])))
        fh.write(struct.pack("<12fH", *nrm, *t[0], *t[1], *t[2], 0))

xs = [v[0] for t in tris for v in t]; ys = [v[1] for t in tris for v in t]
print(f"wrote {out}")
print(f"triangles: {len(tris)}  shells: {len(shells)}  tips: {len(tips)}  scale: {k:.3f}")
print(f"size: X {max(xs)-min(xs):.1f} mm  Y {max(ys)-min(ys):.1f} mm  Z {TARGET_HEIGHT:.1f} mm")
