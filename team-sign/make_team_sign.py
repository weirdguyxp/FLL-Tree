"""Generate a 6-inch "Cheese n' Mac" FLL team name sign with Amazon rainforest trees.

BioGlow theme: the sign is built in three stacked height levels so it can be
printed flat with two filament changes and no supports:

    0.0 - 2.4 mm  base      (dark green / brown)  board + tree silhouette backing
    2.4 - 3.8 mm  mid       (leaf green)          trees, bushes, frame, letter outlines
    3.8 - 6.0 mm  top       (GLOW filament)       letters, glowing mushrooms, fireflies

Pure Python, no extra packages. Run:  python make_team_sign.py [seed] [--standing]
--standing adds a tab under the board and also writes a matching stand, so the sign
stands upright (leaning back 8 degrees). Both parts still print flat with no supports.
Uses the Cooper Black font that ships with Windows (C:\\Windows\\Fonts\\COOPBL.TTF).
"""
import math, random, struct, os, sys, zlib, operator

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
STANDING = "--standing" in sys.argv      # add a bottom tab + a matching stand
SEED = int(ARGS[0]) if ARGS else 7
random.seed(SEED)

TEAM = "Cheese n\u2019 Mac"
FONT = r"C:\Windows\Fonts\COOPBL.TTF"
TARGET_W = 152.4                       # 6 inches
Z1, Z2, Z3 = 2.4, 3.8, 6.0             # top of base / mid / glow levels (mm)
TEXT_MAX_W, TEXT_MAX_H = 138.0, 20.0
OUT_STL = os.path.join(HERE, "cheese_n_mac_sign_standing_6in.stl" if STANDING else "cheese_n_mac_sign_6in.stl")
OUT_STAND = os.path.join(HERE, "cheese_n_mac_sign_stand.stl")
OUT_ASSEMBLED = os.path.join(HERE, "images", "cheese_n_mac_standing_assembled.stl")
# standing version: tab under the board that slots into the stand
TAB_H, TAB_INSET = (7.0, 20.0) if STANDING else (0.0, 0.0)
LEAN = 8.0                             # degrees the sign leans back in its stand
OUT_PNG = os.path.join(HERE, "images", "cheese_n_mac_sign_standing.png" if STANDING else "cheese_n_mac_sign.png")

# ======================================================================
# Raster canvas (0.1 mm pixels). Shapes are painted into masks, which are
# then traced into smooth outlines and extruded (see signlib.py).
# ======================================================================
import signlib
signlib.setup(-1.5, -1.5 - TAB_H, int((TARGET_W + 3.0) / 0.1), int((101.5 + TAB_H) / 0.1))
from signlib import *

# ======================================================================
# Scene: board + name, rainforest behind, BioGlow details
# ======================================================================
m1, m2, m3 = new_mask(), new_mask(), new_mask()   # base, mid, glow

font = TTF(FONT)
glyphs = layout(font, TEAM)
gp = [p for g in glyphs for c in g for p in c]
gx0, gx1 = min(p[0] for p in gp), max(p[0] for p in gp)
gy0, gy1 = min(p[1] for p in gp), max(p[1] for p in gp)
S = min(TEXT_MAX_W / (gx1 - gx0), TEXT_MAX_H / (gy1 - gy0))
TEXT_W, TEXT_H = (gx1 - gx0) * S, (gy1 - gy0) * S
MARGIN = 6.5
GY = TEXT_H + 2 * MARGIN                      # board height = forest floor line
tx, ty = (TARGET_W - TEXT_W) / 2 - gx0 * S, MARGIN - gy0 * S
glyphs = [[[(x * S + tx, y * S + ty) for x, y in c] for c in g] for g in glyphs]

# --- the board with a raised frame ---
board = rrect(0, 0, TARGET_W, GY, 6.0)
polygons(m1, [board])
polygons(m2, [rrect(0.7, 0.7, TARGET_W - 0.7, GY - 0.7, 5.3)])
polygons(m2, [rrect(2.5, 2.5, TARGET_W - 2.5, GY - 2.5, 3.5)], 0)
if STANDING:   # full-thickness tab (to the mid level) hidden inside the stand's slot
    polygons(m2, [rrect(TAB_INSET, -TAB_H, TARGET_W - TAB_INSET, 1.5, 1.0, 4)])

GAP, OFF = 0.8, 1.6     # leaf separation groove, base-outline margin
fireflies = []

class Tree:
    """Shapes rendered twice: fattened by OFF into the base, normal into mid."""
    def __init__(self): self.parts = []
    def render(self):
        for mask, off in ((m1, OFF), (m2, 0.0)):
            for kind, *a in self.parts:
                if kind == "poly": polygons(mask, [a[0](off)])
                elif kind == "stroke": stroke(mask, a[0], a[1] + off, a[2] + off)
                elif kind == "leaf":
                    cx, cy, r = a
                    if off: circle(mask, cx, cy, r + off)
                    else: circle(mask, cx, cy, r + GAP, 0); circle(mask, cx, cy, r)

def kapok(cx, w, crown_w, crown_bot, crown_top, n_limbs, n_flies):
    """Emergent kapok: flared buttress trunk, wide limbs, flat umbrella crown."""
    T = Tree(); base_y = GY - 4.0; y_fork = crown_bot + 2.0; ph = random.uniform(0, 6)
    def half(y):
        t = (y - base_y) / (y_fork - base_y)
        return w / 2 * (1 - 0.3 * t) + 0.75 * w * math.exp(-max(0.0, y - GY) / 2.3)
    def xc(y): return cx + 0.5 * math.sin((y - base_y) / (y_fork - base_y) * 2.4 + ph)
    def trunk(off):
        ys = [base_y + (y_fork + 1 - base_y) * k / 50 for k in range(51)]
        return [(xc(y) + half(y) + off, y) for y in ys] + [(xc(y) - half(y) - off, y) for y in reversed(ys)]
    T.parts.append(("poly", trunk))
    h = crown_top - crown_bot
    for i in range(n_limbs):
        s = -1 + 2 * i / (n_limbs - 1)
        start = (xc(y_fork - 3) + s * w * 0.2, y_fork - 3 - 1.5 * abs(s))
        end = (cx + s * crown_w * 0.40 + random.uniform(-1, 1), crown_bot + h * (0.22 + 0.15 * (1 - abs(s))))
        ctrl = (cx + s * crown_w * 0.30, start[1] + 0.8 + 2.5 * (1 - abs(s)))
        T.parts.append(("stroke", bezier(start, ctrl, end), w * 0.30 * (1 - 0.25 * abs(s)), max(0.9, w * 0.14)))
    # umbrella crown: flat underside, broad dome; ring of clumps on the outline,
    # then smaller clumps filling in, painted top-down so lower ones sit in front
    def top_y(u): return crown_bot + h * (1.0 - 0.38 * u ** 4 - 0.12 * u * u)
    hw = crown_w / 2; ring = []
    for q in range(int(crown_w / (h * 0.17)) + 1):
        u = -1 + 2 * q / int(crown_w / (h * 0.17)); r = h * random.uniform(0.15, 0.21)
        x = cx + u * (hw - r)
        ring.append((x, top_y(u) - r * random.uniform(0.85, 1.05), r))            # dome edge
        ring.append((x + random.uniform(-1, 1), crown_bot + r * random.uniform(0.9, 1.15), r * 0.95))  # underside
    fill = []
    for _ in range(int(crown_w * h / (h * h * 0.03) / 4)):
        u = random.uniform(-0.92, 0.92); r = h * random.uniform(0.12, 0.2)
        y0, y1 = crown_bot + r, top_y(u) - r
        if y1 > y0: fill.append((cx + u * (hw - r), random.uniform(y0, y1), r))
    for c in sorted(ring, key=lambda c: -c[1]) + sorted(fill, key=lambda c: -c[1]):
        T.parts.append(("leaf",) + c)
    T.crown = (cx - hw, crown_bot, cx + hw, crown_top, n_flies)
    T.half, T.xc = half, xc
    return T

def palm(x, lean, height, fronds):
    T = Tree(); top = (x + lean, GY + height)
    trunk = bezier((x, GY - 3), (x, GY + height * 0.5), top, 20)
    T.parts.append(("stroke", trunk, 1.6, 1.1))
    for a, L, droop in fronds:
        a = math.radians(a)
        pts = [(top[0] + L * t * math.cos(a), top[1] + L * t * math.sin(a) - droop * t * t) for t in (k / 16 for k in range(17))]
        T.parts.append(("stroke", pts, 1.4, 0.75))
    T.parts.append(("leaf", top[0], top[1] + 0.3, 1.8))
    return T

center = kapok(TARGET_W / 2, 5.4, 60.0, GY + 20, GY + 50, 5, 7)
left = kapok(37.0, 4.2, 38.0, GY + 13, GY + 36, 4, 4)
right = kapok(TARGET_W - 37.0, 4.2, 38.0, GY + 13, GY + 36, 4, 4)
palm_l = palm(9.0, 2.5, 25.0, [(165, 9.5, 3.5), (140, 10, 2.5), (110, 9, 1.0), (75, 9.5, 1.5), (45, 11, 3.0), (18, 11, 4.0)])
palm_r = palm(TARGET_W - 9.0, -2.5, 25.0, [(15, 9.5, 3.5), (40, 10, 2.5), (70, 9, 1.0), (105, 9.5, 1.5), (135, 11, 3.0), (162, 11, 4.0)])
for t in (center, left, right, palm_l, palm_r):   # back to front
    t.render()

# hanging lianas from the big kapok down to the undergrowth
for x0, sgn in ((TARGET_W / 2 - 17, -1), (TARGET_W / 2 + 15, 1)):
    pts = [(x0 + sgn * 1.2 * math.sin(k / 30 * 7.0), GY + 21.5 - 19.0 * k / 30) for k in range(31)]
    stroke(m2, pts, 0.85); stroke(m1, pts, 0.85)

# undergrowth along the forest floor
for row_y, rr, step in ((3.2, (2.2, 3.4), (4.0, 6.5)), (0.6, (2.4, 4.4), (3.4, 6.0))):
    x = 4.0 + random.uniform(0, 2)
    while x < TARGET_W - 4.0:
        bush = Tree(); bush.parts.append(("leaf", x, GY + row_y + random.uniform(-0.8, 0.8), random.uniform(*rr))); bush.render()
        x += random.uniform(*step)

# --- BioGlow details (top level) ---
def mushroom(x, s):
    stem = [(x - 0.75 * s, GY - 2.5), (x + 0.75 * s, GY - 2.5), (x + 0.55 * s, GY + 3.0 * s), (x - 0.55 * s, GY + 3.0 * s)]
    cy = GY + 2.7 * s
    cap = [(x + 2.6 * s * math.cos(a), cy + 2.1 * s * math.sin(a)) for a in (math.pi * k / 24 for k in range(25))]
    cap += [(x - 1.6 * s, cy - 0.45 * s), (x + 1.6 * s, cy - 0.45 * s)][::-1]
    polygons(m3, [stem]); polygons(m3, [cap])

for mx in (23.0, 56.0, TARGET_W - 56.0, TARGET_W - 23.0):
    mushroom(mx, 1.3); mushroom(mx + random.choice((-4.2, 4.2)), 0.85)
# shelf fungi glowing on the big trunk
for y, side in ((GY + 7.5, 1), (GY + 12.5, -1), (GY + 16.0, 1)):
    ex = center.xc(y) + side * center.half(y)
    polygons(m3, [[(ex + side * 2.1 * math.cos(a) - side * 0.4, y + 0.85 * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(24))]])
# fireflies resting on the leaves (only where the leaf surface is solid)
for t in (center, left, right):
    x0c, y0c, x1c, y1c, want = t.crown; got = []
    for _ in range(4000):
        if len(got) >= want: break
        f = (random.uniform(x0c + 3, x1c - 3), random.uniform(y0c + 2, y1c - 3))
        if all(math.dist(f, g) > 7 for g in got) and solid(m2, f[0], f[1], 1.4): got.append(f)
    fireflies += got
for fx, fy in fireflies:
    circle(m3, fx, fy, 0.9)

# --- the team name: glowing letters with a green outline ---
for g in glyphs:
    polygons(m3, g); polygons(m2, g)
    for c in g: stroke(m2, c + c[:1], 1.1)

# ======================================================================
# Trace masks -> smooth polygons -> triangulated, extruded solids
# ======================================================================
shells, levels = [], []
for name, m, z in (("base", m1, Z1), ("mid", m2, Z2), ("glow", m3, Z3)):
    polys = mask_polys(m); levels.append((name, len(polys)))
    for outer, holes in polys:
        t = []; extrude(outer, holes, 0.0, z, t); shells.append(t)

# whole sign must be one connected piece
union = [bytearray(bytes(map(operator.or_, map(operator.or_, a, b), c))) for a, b, c in zip(m1, m2, m3)]
pieces = len(mask_polys(union))

# ---------- scale XY to exactly 6 in wide, check, write binary STL ----------
allx = [v[0] for s in shells for t in s for v in t]; ally = [v[1] for s in shells for t in s for v in t]
k = TARGET_W / (max(allx) - min(allx)); mx, my = min(allx), min(ally)
def tf(v): return ((v[0] - mx) * k, (v[1] - my) * k, v[2])
shells = [[tuple(tf(v) for v in t) for t in s] for s in shells]

bad = bad_edges(shells)
tris = [t for s in shells for t in s]
write_stl(OUT_STL, tris, b"Cheese n' Mac - FLL BioGlow rainforest team sign")

# ---------- top-down preview PNG (colour by level, embossed lighting) ----------
os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
write_png(OUT_PNG, (m1, m2, m3), {0: (16, 22, 40), 1: (46, 88, 52), 2: (88, 168, 74), 3: (214, 255, 120)})

xs = [v[0] for t in tris for v in t]; ys = [v[1] for t in tris for v in t]
print(f"wrote {OUT_STL}")
print(f"triangles: {len(tris)}  shells: {len(shells)}  levels: {levels}  fireflies: {len(fireflies)}")
print(f"size: X {max(xs)-min(xs):.1f} mm  Y {max(ys)-min(ys):.1f} mm  Z {Z3:.1f} mm   (text {TEXT_W*k:.1f} x {TEXT_H*k:.1f} mm)")
print(f"connected pieces: {pieces}   non-manifold edges: {bad}   triangulation fallbacks: {FALLBACKS[0]}")

# ======================================================================
# Standing version: a forest-floor stand with a slot that leans the sign back
# ======================================================================

if STANDING:
    SL, SD, SH, CH = TARGET_W, 34.0, 12.0, 3.0         # stand length, depth, height, top chamfer
    FIT = 0.35                                          # total clearance across the slot
    tab_x0, tab_x1 = (TAB_INSET - mx) * k, (TARGET_W - TAB_INSET - mx) * k
    tab_t, tab_h = Z2, TAB_H * k                       # tab thickness and height (final mm)
    sw, sdep = tab_t + FIT, tab_h + 0.6                 # slot width and depth
    yc, zb, tl = 3.0, SH - sdep, math.tan(math.radians(LEAN))
    def yslot(z, side): return yc + side * sw / 2 - (SH - z) * tl   # slot walls lean back (+y) going up
    notch = [(yslot(zb, -1), zb), (yslot(zb, 1), zb), (yslot(SH, 1), SH), (yslot(SH, -1), SH)]
    body = [(-SD / 2, 0), (SD / 2, 0), (SD / 2, SH - CH), (SD / 2 - CH, SH),
            notch[2], notch[1], notch[0], notch[3], (-SD / 2 + CH, SH), (-SD / 2, SH - CH)]
    s0, s1 = tab_x0 - 0.5, tab_x1 + 0.5
    stand = [prism_x(body, 0.0, SL), prism_x(notch, 0.0, s0), prism_x(notch, s1, SL)]
    # forest-floor touch: a row of low rounded "roots" along the front chamfer
    for q in range(9):
        x = 10 + q * (SL - 20) / 8
        rt = [(-SD / 2 + 0.2, SH - CH - 1.2), (-SD / 2 + CH + 1.0, SH - 0.2), (-SD / 2 + CH + 2.2, SH - 0.2), (-SD / 2 + 1.0, SH - CH - 2.0)]
        stand.append(prism_x([(y_, z_ + 0.6) for y_, z_ in rt], x - 2.5, x + 2.5))
    stand_tris = [t for s_ in stand for t in s_]
    # move so the stand sits at y >= 0 for printing
    stand_tris = [tuple((v[0], v[1] + SD / 2, v[2]) for v in t) for t in stand_tris]
    write_stl(OUT_STAND, stand_tris, b"Cheese n' Mac sign stand - FLL BioGlow")

    # assembled view (for pictures only): sign upright in the slot, leaning back
    a = math.radians(LEAN); py, pz = yslot(zb, 0) + SD / 2, zb
    def place(v):
        dy, dz = -(v[2] - tab_t / 2), v[1] + 0.6
        return (v[0], py + dy * math.cos(a) + dz * math.sin(a), pz - dy * math.sin(a) + dz * math.cos(a))
    lvl = lambda t: max(v[2] for v in t)
    pal = lambda z: (214, 255, 120) if z > Z2 + 0.01 else (88, 168, 74) if z > Z1 + 0.01 else (46, 88, 52)
    write_stl(OUT_ASSEMBLED, stand_tris + [tuple(place(v) for v in t) for t in tris], b"assembled preview",
              [(110, 78, 52)] * len(stand_tris) + [pal(lvl(t)) for t in tris])
    sb = 0
    for s_ in stand:
        e = {}
        for t in s_:
            for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): e[(p, q)] = e.get((p, q), 0) + 1
        sb += sum(1 for (p, q), c in e.items() if c != 1 or e.get((q, p), 0) != 1)
    print(f"wrote {OUT_STAND}  ({SL:.1f} x {SD:.1f} x {SH:.1f} mm, slot {sw:.2f} x {s1 - s0:.1f} mm, {sdep:.1f} deep, lean {LEAN:.0f} deg, non-manifold edges: {sb})")
    print(f"tab: {tab_x1 - tab_x0:.1f} x {tab_h:.1f} mm, {tab_t:.1f} mm thick")
