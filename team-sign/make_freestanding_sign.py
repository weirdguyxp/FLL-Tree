"""Generate a free-standing 6-inch "Cheese n' Mac" FLL team sign (no base or stand needed).

A new design, separate from make_team_sign.py: the team name is stacked in two rows
("Cheese" over "n' Mac") on a fallen mossy log. Two kapok trees grow from the ends of
the log, and their limbs meet in an arch of pointed rainforest leaves over the name.
Monstera leaves, glowing mushrooms and fireflies add the BioGlow touch.

It is a thick silhouette with relief on the front. Print it lying on its back (no
supports), then stand it up on the flat bottom of the log:

    0.0 - 12.0 mm  body     the whole silhouette (this depth is what lets it stand)
    up to 13.6 mm  mid      log, trees, leaves, outline around the letters
    up to 15.2 mm  top      letters, mushrooms, fireflies (glow filament if you like)

Pure Python, no extra packages. Run:  python make_freestanding_sign.py [seed]
Uses the Snap ITC font that ships with Windows (C:\\Windows\\Fonts\\SNAP____.TTF).
"""
import math, random, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
SEED = int(ARGS[0]) if ARGS else 5
random.seed(SEED)

ROWS = ("Cheese", "n\u2019 Mac")
FONT = r"C:\Windows\Fonts\SNAP____.TTF"
TARGET_W = 152.4                        # 6 inches wide
Z1, Z2, Z3 = 12.0, 13.6, 15.2           # body / mid relief / top relief (mm)
TEXT_MAX_W, ROW_MAX_H, ROW_GAP = 122.0, 24.0, 2.5
LOG_H = 10.0                            # the log the sign stands on
OUT_STL = os.path.join(HERE, "cheese_n_mac_freestanding_6in.stl")
OUT_PNG = os.path.join(HERE, "images", "cheese_n_mac_freestanding.png")
OUT_VIEW = os.path.join(HERE, "images", "cheese_n_mac_freestanding_view.stl")

import signlib
signlib.setup(-2.0, -3.0, int((TARGET_W + 4.0) / 0.1), int(112.0 / 0.1))
from signlib import *

m1, m2, m3 = new_mask(), new_mask(), new_mask()      # body, mid relief, top relief
OFF, GAP = 1.8, 0.8      # body margin around shapes, groove between overlapping leaves
CX = TARGET_W / 2

# ---------- the name: two stacked rows, centred, sitting on the log ----------
font = TTF(FONT)
rows = []
for txt in ROWS:
    gl = layout(font, txt); gp = [p for g in gl for c in g for p in c]
    rows.append((gl, min(p[0] for p in gp), max(p[0] for p in gp), min(p[1] for p in gp), max(p[1] for p in gp)))
S = min(min(TEXT_MAX_W / (r[2] - r[1]) for r in rows), min(ROW_MAX_H / (r[4] - r[3]) for r in rows))
y = LOG_H - 1.2                         # letters overlap the top of the log a little
placed = []
for gl, x0, x1, y0, y1 in reversed(rows):     # bottom row first
    dx, dy = CX - (x0 + x1) / 2 * S, y - y0 * S
    placed.append([[[(px * S + dx, py * S + dy) for px, py in c] for c in g] for g in gl])
    placed[-1] = (placed[-1], (x1 - x0) * S)
    y += (y1 - y0) * S + ROW_GAP
TEXT_TOP = y - ROW_GAP
ROW2_W = placed[0][1]                    # width of the bottom row ("n' Mac")

# ---------- shapes that go in the mid level, with a fattened copy in the body ----------
parts = []      # (kind, args) rendered into m1 with OFF and into m2 as-is
def leaf_poly(bx, by, ang, L, W, off=0.0, n=14):
    """Pointed rainforest leaf from its base point (bx, by) towards angle ang."""
    ca, sa = math.cos(ang), math.sin(ang); pts = []
    for side in (1, -1):
        rng = range(n + 1) if side == 1 else range(n, -1, -1)
        for k in rng:
            t = k / n; hw = W / 2 * math.sin(math.pi * t) ** 0.75 * (1 - 0.25 * t) + off
            a = -off + (L + 2 * off) * t
            pts.append((bx + a * ca - side * hw * sa, by + a * sa + side * hw * ca))
    return pts

def monstera_poly(loc, r):
    """Heart-shaped monstera leaf; tip points along the leaf's direction (local -v)."""
    pts = []
    for k in range(48):
        t = 2 * math.pi * k / 48
        u = 16 * math.sin(t) ** 3; v = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append(loc(u * r / 17, v * r / 17))
    return pts

def render(mask, off):
    for kind, *a in parts:
        if kind == "poly": polygons(mask, [a[0](off)])
        elif kind == "stroke": stroke(mask, a[0], a[1] + off, a[2] + off)
        elif kind == "leaf":
            bx, by, ang, L, W = a
            if off: polygons(mask, [leaf_poly(bx, by, ang, L, W, off)])
            else:
                polygons(mask, [leaf_poly(bx, by, ang, L, W, GAP)], 0)
                polygons(mask, [leaf_poly(bx, by, ang, L, W)])
                ca, sa = math.cos(ang), math.sin(ang)       # midrib groove
                stroke(mask, [(bx + L * 0.12 * ca, by + L * 0.12 * sa), (bx + L * 0.8 * ca, by + L * 0.8 * sa)], 0.35, 0.3, 0)
        elif kind == "monstera":
            cx, cy, r, ang = a
            loc = lambda u, v: (cx + u * math.cos(ang + math.pi / 2) - v * math.sin(ang + math.pi / 2),
                                cy + u * math.sin(ang + math.pi / 2) + v * math.cos(ang + math.pi / 2))
            if off: polygons(mask, [monstera_poly(loc, r + off)])
            else:
                polygons(mask, [monstera_poly(loc, r + GAP)], 0); polygons(mask, [monstera_poly(loc, r)])
                for deg in (25, -10, -42, 155, 190, 222):     # the famous slits, cut in from the edge
                    t = math.radians(deg)
                    stroke(mask, [loc(r * 0.38 * math.cos(t), r * 0.38 * math.sin(t) - r * 0.1),
                                  loc(r * 1.2 * math.cos(t), r * 1.2 * math.sin(t) - r * 0.1)], 0.4, 0.55, 0)
                for u in (-0.4, 0.4): circle(mask, *loc(u * r, -0.28 * r), 0.55, 0)     # little holes
                stroke(mask, [loc(0, 0.3 * r), loc(0, -0.8 * r)], 0.35, 0.3, 0)         # midrib

# the fallen log (flat underside is the foot), with bark grooves and a cut end showing rings
parts.append(("poly", lambda off: rrect(1.0 - off, -2.0, TARGET_W - 1.0 + off, LOG_H + off, 5.0 + off)))

# two kapok trees growing from the log ends
ARCH = ((9.0, TEXT_TOP + 3.0), (CX, TEXT_TOP + 46.0), (TARGET_W - 9.0, TEXT_TOP + 3.0))
def arch(t): return ((1-t)**2*ARCH[0][0] + 2*(1-t)*t*ARCH[1][0] + t*t*ARCH[2][0],
                     (1-t)**2*ARCH[0][1] + 2*(1-t)*t*ARCH[1][1] + t*t*ARCH[2][1])
for side in (-1, 1):
    xb = CX + side * (CX - 8.0); top = ARCH[0][1] if side < 0 else ARCH[2][1]
    def trunk(off, xb=xb, top=top, side=side):
        ys = [2.0 + (top + 1.0 - 2.0) * k / 40 for k in range(41)]
        def half(y): return 3.4 - 1.3 * (y - 2.0) / top + 3.4 * math.exp(-max(0.0, y - LOG_H) / 2.6)
        def xc(y): return xb + side * 1.2 * math.sin((y - 2.0) / top * math.pi) - side * 0.6 * (y / top)
        return [(xc(y) + half(y) + off, y) for y in ys] + [(xc(y) - half(y) - off, y) for y in reversed(ys)]
    parts.append(("poly", trunk))
    ts = [k / 20 for k in range(11)] if side < 0 else [1 - k / 20 for k in range(11)]
    parts.append(("stroke", [arch(t) for t in ts], 2.3, 1.3))          # limb along the arch
    # a smaller side branch reaching outwards
    b0 = arch(0.12 if side < 0 else 0.88)
    parts.append(("stroke", bezier(b0, (b0[0] + side * -1.0, b0[1] + 6), (b0[0] + side * -3.5, b0[1] + 10)), 1.3, 0.9))

# leaf canopy along the arch: fans of pointed leaves, top ones painted first
leaves = []
def add_leaf(bx, by, ang, L, W):
    tip = (bx + L * math.cos(ang), by + L * math.sin(ang))
    if 1.0 <= tip[0] <= TARGET_W - 1.0 and tip[1] > TEXT_TOP + 1.5: leaves.append((bx, by, ang, L, W))
for q in range(15):
    t = q / 14; bx, by = arch(t)
    tx_, ty_ = (2 * (1 - t) * (ARCH[1][0] - ARCH[0][0]) + 2 * t * (ARCH[2][0] - ARCH[1][0]),
                2 * (1 - t) * (ARCH[1][1] - ARCH[0][1]) + 2 * t * (ARCH[2][1] - ARCH[1][1]))
    up = math.atan2(tx_, -ty_)                # normal of the arch, pointing outwards (up)
    for f in range(5):
        a = up + math.radians(-70 + 35 * f + random.uniform(-8, 8))
        add_leaf(bx, by, a, random.uniform(9.5, 13.0), random.uniform(4.6, 5.8))
    if 0.2 < t < 0.8:                        # a few hanging down under the arch
        for a in (-100, -80):
            add_leaf(bx + random.uniform(-1, 1), by, math.radians(a + random.uniform(-12, 12)), random.uniform(6.5, 8.5), 4.2)
for lf in sorted(leaves, key=lambda l: -(l[1] + l[3] * math.sin(l[2]))):
    parts.append(("leaf",) + lf)

# monstera leaves on the log, beside the bottom row of letters
gap_x = (TARGET_W - ROW2_W) / 2
for side in (-1, 1):
    mx_ = CX + side * (ROW2_W / 2 + gap_x * 0.5)
    parts.append(("monstera", mx_, LOG_H + 8.0, min(8.0, gap_x * 0.45), math.radians(90 + side * 30)))

render(m1, OFF); render(m2, 0.0)

# bark grooves and the cut log end (rings)
for yy, x0, x1 in ((3.2, 14, 70), (6.8, 30, 118), (3.6, 84, 140)):
    stroke(m2, [(x0 + (x1 - x0) * k / 30, yy + 0.5 * math.sin(k * 0.9)) for k in range(31)], 0.35, 0.35, 0)
ex, ey = 6.6, LOG_H / 2 - 0.4
for rr in (4.6, 3.1, 1.7):
    stroke(m2, [(ex + rr * math.cos(2 * math.pi * k / 40), ey + rr * math.sin(2 * math.pi * k / 40)) for k in range(41)], 0.3, 0.3, 0)

# ---------- BioGlow details (top level) ----------
def mushroom(x, base, s):
    stem = [(x - 0.8 * s, base - 1.5), (x + 0.8 * s, base - 1.5), (x + 0.6 * s, base + 3.0 * s), (x - 0.6 * s, base + 3.0 * s)]
    cy = base + 2.7 * s
    cap = [(x + 2.7 * s * math.cos(a), cy + 2.2 * s * math.sin(a)) for a in (math.pi * k / 24 for k in range(25))]
    cap += [(x + 1.7 * s, cy - 0.45 * s), (x - 1.7 * s, cy - 0.45 * s)][::-1]
    for msk in (m3, m1): polygons(msk, [stem]); polygons(msk, [cap])
for side in (-1, 1):
    xm = CX + side * (ROW2_W / 2 + 3.5)
    mushroom(xm, LOG_H, 1.25); mushroom(xm + side * 3.8, LOG_H, 0.8)

fireflies = []      # resting on leaves, halfway between the midrib and the edge
for bx, by, ang, L, W in random.sample(leaves, len(leaves)):
    if len(fireflies) >= 12: break
    side = random.choice((-1, 1)); t = random.uniform(0.35, 0.55)
    f = (bx + L * t * math.cos(ang) - side * W * 0.24 * math.sin(ang), by + L * t * math.sin(ang) + side * W * 0.24 * math.cos(ang))
    if all(math.dist(f, g) > 9 for g in fireflies) and solid(m2, f[0], f[1], 0.75): fireflies.append(f)
for fx, fy in fireflies: circle(m3, fx, fy, 0.8)

# ---------- the letters: top level, with an outline and a chunky body behind ----------
for gls, _w in placed:
    for g in gls:
        polygons(m3, g); polygons(m2, g); polygons(m1, g)
        for c in g:
            stroke(m2, c + c[:1], 1.2); stroke(m1, c + c[:1], 1.2 + OFF)

# flat foot: nothing below the bottom of the log
for msk in (m1, m2, m3):
    for j in rows_between(Y0, -0.0001): msk[j][:] = bytes(NX)

# ======================================================================
# Trace, extrude, check, write
# ======================================================================
shells, levels = [], []
for name, m, z in (("body", m1, Z1), ("mid", m2, Z2), ("top", m3, Z3)):
    polys = mask_polys(m); levels.append((name, len(polys)))
    for outer, holes in polys:
        t = []; extrude(outer, holes, 0.0, z, t); shells.append(t)
union = [bytearray(max(v) for v in zip(a, b, c)) for a, b, c in zip(m1, m2, m3)]
pieces = len(mask_polys(union))

allx = [v[0] for s in shells for t in s for v in t]; ally = [v[1] for s in shells for t in s for v in t]
k = TARGET_W / (max(allx) - min(allx)); mx, my = min(allx), min(ally)
def tf(v): return ((v[0] - mx) * k, (v[1] - my) * k, v[2])
shells = [[tuple(tf(v) for v in t) for t in s] for s in shells]
bad = bad_edges(shells)
tris = [t for s in shells for t in s]
write_stl(OUT_STL, tris, b"Cheese n' Mac free-standing team sign - FLL BioGlow")
os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
write_png(OUT_PNG, (m1, m2, m3), {0: (16, 22, 40), 1: (46, 88, 52), 2: (88, 168, 74), 3: (214, 255, 120)})

# ---------- will it stand?  centre of mass vs. the footprint on the table ----------
# Standing up, height = y and depth = z (back at 0). Each pixel column is solid from z=0
# to its highest level, so the centre of mass is a depth-weighted average.
lev = (Z1, Z2, Z3); sv = sy = sz = 0.0
for j in range(NY):
    r1, r2, r3 = m1[j], m2[j], m3[j]; yy = rowy(j)
    for i in range(NX):
        d = Z3 if r3[i] else Z2 if r2[i] else Z1 if r1[i] else 0.0
        if d: sv += d; sy += d * yy; sz += d * d / 2
cg_h, cg_d = (sy / sv - my) * k, sz / sv
j0 = rows_between(0.0, 0.1)[0]          # bottom row of pixels
foot = [i for i in range(NX) if m1[j0][i] or m2[j0][i] or m3[j0][i]]
foot_d = max(Z2 if m2[j0][i] else Z3 if m3[j0][i] else Z1 for i in foot)
back_tip = math.degrees(math.atan2(cg_d, cg_h)); front_tip = math.degrees(math.atan2(foot_d - cg_d, cg_h))
foot_len = (len(foot) * RES) * k

# ---------- upright, coloured copy for the 3D viewer (picture only) ----------
pal = lambda t: (214, 255, 120) if max(v[2] for v in t) > Z2 + 0.01 else (88, 168, 74) if max(v[2] for v in t) > Z1 + 0.01 else (60, 110, 60)
write_stl(OUT_VIEW, [tuple((v[0], Z3 - v[2], v[1]) for v in t) for t in tris], b"free-standing sign preview",
          [pal(t) for t in tris])

xs = [v[0] for t in tris for v in t]; ys = [v[1] for t in tris for v in t]
print(f"wrote {OUT_STL}")
print(f"triangles: {len(tris)}  shells: {len(shells)}  levels: {levels}  fireflies: {len(fireflies)}")
print(f"size: {max(xs)-min(xs):.1f} wide x {max(ys)-min(ys):.1f} tall x {Z3:.1f} deep mm   (letters {S*k:.4f} mm/unit)")
print(f"connected pieces: {pieces}   non-manifold edges: {bad}   triangulation fallbacks: {FALLBACKS[0]}")
print(f"standing: foot {foot_len:.1f} x {foot_d:.1f} mm, centre of mass {cg_h:.1f} mm up, {cg_d:.1f} mm from the back")
print(f"          tips over only past {back_tip:.1f} deg backwards / {front_tip:.1f} deg forwards")
