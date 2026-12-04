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
# then traced into smooth outlines and extruded.
# ======================================================================
RES = 0.1
X0, Y0 = -1.5, -1.5 - TAB_H
NX = int((TARGET_W + 3.0) / RES)
NY = int((101.5 + TAB_H) / RES)
ONE, ZERO = b"\x01", b"\x00"

def new_mask(): return [bytearray(NX) for _ in range(NY)]
def colf(x): return (x - X0) / RES - 0.5
def rowy(j): return Y0 + (j + 0.5) * RES
def rows_between(ya, yb):
    j0 = max(0, math.ceil((ya - Y0) / RES - 0.5)); j1 = min(NY - 1, math.floor((yb - Y0) / RES - 0.5))
    return range(j0, j1 + 1)
def fill_span(m, j, xa, xb, v):
    i0 = max(0, math.ceil(colf(xa))); i1 = min(NX - 1, math.floor(colf(xb)))
    if i1 >= i0: m[j][i0:i1 + 1] = (ONE if v else ZERO) * (i1 - i0 + 1)

def circle(m, cx, cy, r, v=1):
    for j in rows_between(cy - r, cy + r):
        h = r * r - (rowy(j) - cy) ** 2
        if h > 0:
            h = math.sqrt(h); fill_span(m, j, cx - h, cx + h, v)

def polygons(m, contours, v=1):
    """Nonzero-winding scanline fill of one or more closed contours."""
    edges = []
    for c in contours:
        for k in range(len(c)):
            (x1, y1), (x2, y2) = c[k], c[(k + 1) % len(c)]
            if y1 != y2: edges.append((x1, y1, x2, y2))
    if not edges: return
    ys = [e[1] for e in edges] + [e[3] for e in edges]
    for j in rows_between(min(ys), max(ys)):
        y = rowy(j); xs = []
        for x1, y1, x2, y2 in edges:
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append((x1 + (y - y1) * (x2 - x1) / (y2 - y1), 1 if y2 > y1 else -1))
        xs.sort(); w = 0; start = 0
        for x, d in xs:
            nw = w + d
            if w == 0 and nw != 0: start = x
            elif w != 0 and nw == 0: fill_span(m, j, start, x, v)
            w = nw

def stroke(m, pts, r0, r1=None, v=1):
    """Tapered thick polyline (a string of overlapping discs)."""
    r1 = r0 if r1 is None else r1
    segs = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(segs) or 1.0; s = 0.0
    for (a, b), L in zip(zip(pts, pts[1:]), segs):
        n = max(1, int(L / max(0.12, 0.25 * min(r0, r1))))
        for k in range(n + 1):
            t = k / n; r = r0 + (r1 - r0) * (s + L * t) / total
            circle(m, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r, v)
        s += L

def rrect(x0, y0, x1, y1, r, n=10):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def bezier(p0, p1, p2, n=24):
    return [((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0], (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1])
            for t in (k / n for k in range(n + 1))]

# ======================================================================
# Minimal TrueType reader (glyf outlines, cmap format 4, kern format 0)
# ======================================================================
class TTF:
    def __init__(self, path):
        d = self.d = open(path, "rb").read()
        self.t = {}
        for k in range(struct.unpack(">H", d[4:6])[0]):
            tag, _, off, ln = struct.unpack(">4sIII", d[12 + 16 * k:28 + 16 * k])
            self.t[tag.decode("latin1")] = off
        h = self.t["head"]
        self.upem = struct.unpack(">H", d[h + 18:h + 20])[0]
        locfmt = struct.unpack(">h", d[h + 50:h + 52])[0]
        ng = struct.unpack(">H", d[self.t["maxp"] + 4:self.t["maxp"] + 6])[0]
        lo = self.t["loca"]
        if locfmt == 0: self.loca = [2 * v for v in struct.unpack(">%dH" % (ng + 1), d[lo:lo + 2 * (ng + 1)])]
        else: self.loca = list(struct.unpack(">%dI" % (ng + 1), d[lo:lo + 4 * (ng + 1)]))
        nhm = struct.unpack(">H", d[self.t["hhea"] + 34:self.t["hhea"] + 36])[0]
        hm = self.t["hmtx"]
        self.adv = [struct.unpack(">H", d[hm + 4 * i:hm + 4 * i + 2])[0] for i in range(nhm)]
        self._cmap(); self._kern()

    def _cmap(self):
        d, base = self.d, self.t["cmap"]; best = None
        for k in range(struct.unpack(">H", d[base + 2:base + 4])[0]):
            pid, eid, off = struct.unpack(">HHI", d[base + 4 + 8 * k:base + 12 + 8 * k])
            if struct.unpack(">H", d[base + off:base + off + 2])[0] == 4 and (best is None or (pid, eid) == (3, 1)):
                best = base + off
        o = best; sx2 = struct.unpack(">H", d[o + 6:o + 8])[0]; n = sx2 // 2
        self.c_end = struct.unpack(">%dH" % n, d[o + 14:o + 14 + sx2])
        self.c_start = struct.unpack(">%dH" % n, d[o + 16 + sx2:o + 16 + 2 * sx2])
        self.c_delta = struct.unpack(">%dh" % n, d[o + 16 + 2 * sx2:o + 16 + 3 * sx2])
        self.c_rpos = o + 16 + 3 * sx2
        self.c_roff = struct.unpack(">%dH" % n, d[self.c_rpos:self.c_rpos + sx2])

    def gid(self, ch):
        c = ord(ch)
        for s in range(len(self.c_end)):
            if self.c_start[s] <= c <= self.c_end[s]:
                if self.c_roff[s] == 0: return (c + self.c_delta[s]) & 0xFFFF
                p = self.c_rpos + 2 * s + self.c_roff[s] + 2 * (c - self.c_start[s])
                g = struct.unpack(">H", self.d[p:p + 2])[0]
                return (g + self.c_delta[s]) & 0xFFFF if g else 0
        return 0

    def _kern(self):
        self.kern = {}
        if "kern" not in self.t: return
        d, o = self.d, self.t["kern"]
        if struct.unpack(">H", d[o:o + 2])[0] != 0: return
        p = o + 4
        for _ in range(struct.unpack(">H", d[o + 2:o + 4])[0]):
            _, ln, cov = struct.unpack(">HHH", d[p:p + 6])
            if cov >> 8 == 0:
                npairs = struct.unpack(">H", d[p + 6:p + 8])[0]
                for k in range(npairs):
                    l, r, v = struct.unpack(">HHh", d[p + 14 + 6 * k:p + 20 + 6 * k]); self.kern[(l, r)] = v
            p += ln

    def advance(self, g): return self.adv[min(g, len(self.adv) - 1)]

    def outline(self, g):
        d = self.d; off = self.t["glyf"] + self.loca[g]
        if self.loca[g + 1] == self.loca[g]: return []
        nc = struct.unpack(">h", d[off:off + 2])[0]; p = off + 10
        if nc >= 0:
            ends = struct.unpack(">%dH" % nc, d[p:p + 2 * nc]); p += 2 * nc
            p += 2 + struct.unpack(">H", d[p:p + 2])[0]
            npts = ends[-1] + 1 if nc else 0; flags = []
            while len(flags) < npts:
                f = d[p]; p += 1; flags.append(f)
                if f & 8: flags.extend([f] * d[p]); p += 1
            coords = []
            for short, same in ((2, 16), (4, 32)):
                v, vals = 0, []
                for f in flags:
                    if f & short: v += d[p] if f & same else -d[p]; p += 1
                    elif not f & same: v += struct.unpack(">h", d[p:p + 2])[0]; p += 2
                    vals.append(v)
                coords.append(vals)
            out, s = [], 0
            for e in ends:
                out.append([(coords[0][i], coords[1][i], flags[i] & 1) for i in range(s, e + 1)]); s = e + 1
            return out
        out = []
        while True:
            fl, sub = struct.unpack(">HH", d[p:p + 4]); p += 4
            if fl & 1: a1, a2 = struct.unpack(">hh", d[p:p + 4]); p += 4
            else: a1, a2 = struct.unpack(">bb", d[p:p + 2]); p += 2
            xx, xy, yx, yy = 1.0, 0.0, 0.0, 1.0
            if fl & 8: xx = yy = struct.unpack(">h", d[p:p + 2])[0] / 16384; p += 2
            elif fl & 0x40: xx, yy = (v / 16384 for v in struct.unpack(">hh", d[p:p + 4])); p += 4
            elif fl & 0x80: xx, xy, yx, yy = (v / 16384 for v in struct.unpack(">hhhh", d[p:p + 8])); p += 8
            dx, dy = (a1, a2) if fl & 2 else (0, 0)
            for c in self.outline(sub):
                out.append([(xx * x + yx * y + dx, xy * x + yy * y + dy, on) for x, y, on in c])
            if not fl & 0x20: return out

def flatten(contour, steps=10):
    e = []
    n = len(contour)
    for i in range(n):
        x, y, on = contour[i]; x2, y2, on2 = contour[(i + 1) % n]
        e.append((x, y, on))
        if not on and not on2: e.append(((x + x2) / 2, (y + y2) / 2, 1))
    k = next(i for i, p in enumerate(e) if p[2]); e = e[k:] + e[:k]
    out, m, i = [], len(e), 0
    while i < m:
        p0, p1 = e[i], e[(i + 1) % m]
        if p1[2]: out.append(p0[:2]); i += 1
        else:
            p2 = e[(i + 2) % m]
            out.extend(bezier(p0, p1, p2, steps)[:-1]); i += 2
    return out

def layout(font, text):
    pen, prev, glyphs = 0, None, []
    for ch in text:
        g = font.gid(ch) or font.gid("'")
        if prev is not None: pen += font.kern.get((prev, g), 0)
        glyphs.append([[(x + pen, y) for x, y in flatten(c)] for c in font.outline(g)])
        pen += font.advance(g); prev = g
    return [g for g in glyphs if g]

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
def solid(m, x, y, r):
    for j in rows_between(y - r, y + r):
        for i in range(max(0, math.ceil(colf(x - r))), min(NX, math.floor(colf(x + r)) + 1)):
            if not m[j][i]: return False
    return True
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
def march(m):
    """Marching squares on pixel centres; filled side kept on the left (outer CCW)."""
    nxt = {}
    for j in range(NY - 1):
        a, b = m[j], m[j + 1]
        if a == b and a.count(1) in (0, NX): continue
        cand = set()
        for s in (bytes(map(operator.xor, a, a[1:])), bytes(map(operator.xor, b, b[1:]))):
            k = s.find(1)
            while k != -1: cand.add(k); k = s.find(1, k + 1)
        s = bytes(map(operator.xor, a, b)); k = s.find(1)
        while k != -1: cand.update((k - 1, k)); k = s.find(1, k + 1)
        for i in cand:
            if i < 0 or i >= NX - 1: continue
            c = (a[i], a[i + 1], b[i + 1], b[i])
            e = ((2 * i + 1, 2 * j), (2 * i + 2, 2 * j + 1), (2 * i + 1, 2 * j + 2), (2 * i, 2 * j + 1))
            if c[0] == c[2] and c[1] == c[3] and c[0] != c[1]:
                for q in range(4):
                    if c[q]: nxt[e[q]] = e[q - 1]
            else:
                io = oi = None
                for q in range(4):
                    if c[q] and not c[(q + 1) % 4]: io = q
                    if not c[q] and c[(q + 1) % 4]: oi = q
                if io is not None: nxt[e[io]] = e[oi]
    out = []
    while nxt:
        st, en = nxt.popitem(); ring = [st]; p = en
        while p != st:
            ring.append(p); p = nxt.pop(p)
        out.append([(X0 + (u / 2 + 0.5) * RES, Y0 + (v / 2 + 0.5) * RES) for u, v in ring])
    return out

def smooth(c, it=2):
    for _ in range(it):
        n = len(c)
        c = [(0.25 * c[i - 1][0] + 0.5 * c[i][0] + 0.25 * c[(i + 1) % n][0],
              0.25 * c[i - 1][1] + 0.5 * c[i][1] + 0.25 * c[(i + 1) % n][1]) for i in range(n)]
    return c

def dp_open(pts, tol):
    keep = [False] * len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1: continue
        (ax, ay), (bx, by) = pts[i], pts[j]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
        best, bi = -1.0, -1
        for k in range(i + 1, j):
            px, py = pts[k]
            dd = abs(dx * (py - ay) - dy * (px - ax)) / L if L > 1e-12 else math.hypot(px - ax, py - ay)
            if dd > best: best, bi = dd, k
        if best > tol: keep[bi] = True; st += [(i, bi), (bi, j)]
    return [p for p, k in zip(pts, keep) if k]

def dp_closed(c, tol=0.03):
    if len(c) < 8: return c
    far = max(range(len(c)), key=lambda i: (c[i][0] - c[0][0]) ** 2 + (c[i][1] - c[0][1]) ** 2)
    return dp_open(c[:far + 1], tol)[:-1] + dp_open(c[far:] + c[:1], tol)[:-1]

def sarea(c): return 0.5 * sum(c[i - 1][0] * c[i][1] - c[i][0] * c[i - 1][1] for i in range(len(c)))
def inside(p, c):
    x, y = p; r = False
    for i in range(len(c)):
        (x1, y1), (x2, y2) = c[i - 1], c[i]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): r = not r
    return r

def mask_polys(m, min_area=1.2, min_hole=1.5):
    outers, holes = [], []
    for c in march(m):
        c = dp_closed(smooth(c))
        if len(c) < 3: continue
        A = sarea(c)
        if A > min_area: outers.append((A, c))
        elif A < -min_hole: holes.append(c)
    polys = [(c, []) for A, c in sorted(outers)]
    for h in holes:
        for c, hl in polys:
            if inside(h[0], c): hl.append(h); break
    return polys

def orient(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def seg_hit(p1, p2, q1, q2):
    d1, d2, d3, d4 = orient(q1, q2, p1), orient(q1, q2, p2), orient(p1, p2, q1), orient(p1, p2, q2)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 and d2 and d3 and d4: return True
    for d, p, a, b in ((d3, q1, p1, p2), (d4, q2, p1, p2), (d1, p1, q1, q2), (d2, p2, q1, q2)):
        if d == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]): return True
    return False

def bridge(ring, hole, others):
    """Cut a hole into the ring with a visible two-way bridge edge."""
    hi = max(range(len(hole)), key=lambda i: hole[i][0]); h = hole[hi]
    edges = [(ring[i - 1], ring[i]) for i in range(len(ring))] + \
            [(r[i - 1], r[i]) for r in [hole] + others for i in range(len(r))]
    for k in sorted(range(len(ring)), key=lambda i: (ring[i][0] - h[0]) ** 2 + (ring[i][1] - h[1]) ** 2):
        v = ring[k]; p, n = ring[k - 1], ring[(k + 1) % len(ring)]
        an = math.atan2(n[1] - v[1], n[0] - v[0]); ap = math.atan2(p[1] - v[1], p[0] - v[0])
        ad = math.atan2(h[1] - v[1], h[0] - v[0])
        if not ((ad - an) % (2 * math.pi) < (ap - an) % (2 * math.pi)): continue
        if any(seg_hit(h, v, a, b) for a, b in edges if a != v and b != v and a != h and b != h): continue
        return ring[:k + 1] + hole[hi:] + hole[:hi] + [h, v] + ring[k + 1:]
    raise RuntimeError("no bridge found")

FALLBACKS = [0]
def earclip(ring):
    n = len(ring); xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    prv = [(i - 1) % n for i in range(n)]; nx_ = [(i + 1) % n for i in range(n)]; alive = [True] * n
    G = 1.0; grid = {}
    for i in range(n): grid.setdefault((int(xs[i] // G), int(ys[i] // G)), []).append(i)
    def ar(a, b, c): return (xs[b] - xs[a]) * (ys[c] - ys[a]) - (ys[b] - ys[a]) * (xs[c] - xs[a])
    def ear(a, b, c):
        if ar(a, b, c) <= 1e-12: return False
        tri = ((xs[a], ys[a]), (xs[b], ys[b]), (xs[c], ys[c]))
        for gx in range(int(min(xs[a], xs[b], xs[c]) // G), int(max(xs[a], xs[b], xs[c]) // G) + 1):
            for gy in range(int(min(ys[a], ys[b], ys[c]) // G), int(max(ys[a], ys[b], ys[c]) // G) + 1):
                for p in grid.get((gx, gy), ()):
                    if not alive[p] or p in (a, b, c): continue
                    q = (xs[p], ys[p])
                    if q in tri: continue
                    if orient(tri[0], tri[1], q) >= 0 and orient(tri[1], tri[2], q) >= 0 and orient(tri[2], tri[0], q) >= 0:
                        return False
        return True
    tris, cnt, i, fails, mode = [], n, 0, 0, 0
    while cnt > 3:
        a, c = prv[i], nx_[i]
        if mode == 0: ok = ear(a, i, c)
        elif mode == 1: ok = abs(ar(a, i, c)) <= 1e-9
        else: ok = ar(a, i, c) > 0 or mode == 3
        if ok:
            tris.append((ring[a], ring[i], ring[c])); alive[i] = False
            nx_[a], prv[c] = c, a; cnt -= 1; i = c; fails = 0
            if mode: FALLBACKS[0] += 1; mode = 0
        else:
            i = c; fails += 1
            if fails > cnt: mode += 1; fails = 0
    tris.append((ring[prv[i]], ring[i], ring[nx_[i]]))
    return tris

def extrude(outer, holes, z0, z1, out):
    for r in [outer] + holes:
        for k in range(len(r)):
            (ax, ay), (bx, by) = r[k], r[(k + 1) % len(r)]
            A0, B0, A1, B1 = (ax, ay, z0), (bx, by, z0), (ax, ay, z1), (bx, by, z1)
            out.append((A0, B0, B1)); out.append((A0, B1, A1))
    ring = outer
    hs = sorted(holes, key=lambda h: -max(p[0] for p in h))
    for idx, h in enumerate(hs): ring = bridge(ring, h, hs[idx + 1:])
    for a, b, c in earclip(ring):
        out.append(((a[0], a[1], z1), (b[0], b[1], z1), (c[0], c[1], z1)))
        out.append(((a[0], a[1], z0), (c[0], c[1], z0), (b[0], b[1], z0)))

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

bad = 0
for s in shells:
    e = {}
    for t in s:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): e[(a, b)] = e.get((a, b), 0) + 1
    bad += sum(1 for (a, b), c in e.items() if c != 1 or e.get((b, a), 0) != 1)
tris = [t for s in shells for t in s]

def nrm(t):
    u = (t[1][0]-t[0][0], t[1][1]-t[0][1], t[1][2]-t[0][2]); w = (t[2][0]-t[0][0], t[2][1]-t[0][1], t[2][2]-t[0][2])
    n = (u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]); L = math.sqrt(n[0]**2+n[1]**2+n[2]**2) or 1
    return (n[0]/L, n[1]/L, n[2]/L)
with open(OUT_STL, "wb") as fh:
    fh.write(b"Cheese n' Mac - FLL BioGlow rainforest team sign".ljust(80, b" "))
    fh.write(struct.pack("<I", len(tris)))
    for t in tris: fh.write(struct.pack("<12fH", *nrm(t), *t[0], *t[1], *t[2], 0))

# ---------- top-down preview PNG (colour by level, embossed lighting) ----------
os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
D = 2; cols = {0: (16, 22, 40), 1: (46, 88, 52), 2: (88, 168, 74), 3: (214, 255, 120)}
H = [[(m3[j][i] and 3) or (m2[j][i] and 2) or (m1[j][i] and 1) for i in range(0, NX, D)] for j in range(0, NY, D)]
h, w = len(H), len(H[0]); raw = bytearray()
for jj in range(h - 1, -1, -1):
    raw.append(0)
    for ii in range(w):
        lv = H[jj][ii]; c = cols[lv]
        if lv:
            up = H[min(h - 1, jj + 1)][max(0, ii - 1)]; dn = H[max(0, jj - 1)][min(w - 1, ii + 1)]
            f = 1.0 + 0.35 * (lv - up) - 0.25 * (lv - dn)
            f = max(0.55, min(1.35, f))
            c = tuple(min(255, int(x * f)) for x in c)
        raw += bytes(c)
def chunk(tag, data): return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
with open(OUT_PNG, "wb") as fh:
    fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
             + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

xs = [v[0] for t in tris for v in t]; ys = [v[1] for t in tris for v in t]
print(f"wrote {OUT_STL}")
print(f"triangles: {len(tris)}  shells: {len(shells)}  levels: {levels}  fireflies: {len(fireflies)}")
print(f"size: X {max(xs)-min(xs):.1f} mm  Y {max(ys)-min(ys):.1f} mm  Z {Z3:.1f} mm   (text {TEXT_W*k:.1f} x {TEXT_H*k:.1f} mm)")
print(f"connected pieces: {pieces}   non-manifold edges: {bad}   triangulation fallbacks: {FALLBACKS[0]}")

# ======================================================================
# Standing version: a forest-floor stand with a slot that leans the sign back
# ======================================================================
def write_stl(path, tris, title, colors=None):
    """Binary STL; optional per-triangle RGB colours (the "COLOR=" convention, for previews)."""
    with open(path, "wb") as fh:
        if colors: title = (title + b" COLOR=")[:75] + bytes((0x5A, 0x9A, 0x4A, 0xFF))
        fh.write(title.ljust(80, b" ")[:80]); fh.write(struct.pack("<I", len(tris)))
        for i, t in enumerate(tris):
            a = 0
            if colors:
                r, g, b = colors[i]; a = (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)
            fh.write(struct.pack("<12fH", *nrm(t), *t[0], *t[1], *t[2], a))

def prism_x(profile, x0, x1):
    """Closed solid: a (y, z) profile polygon swept along X from x0 to x1."""
    if sarea(profile) < 0: profile = profile[::-1]
    t = []
    for k_ in range(len(profile)):
        (ay, az), (by, bz) = profile[k_], profile[(k_ + 1) % len(profile)]
        t += [((x0, ay, az), (x1, by, bz), (x1, ay, az)), ((x0, ay, az), (x0, by, bz), (x1, by, bz))]
    for a, b, c in earclip(list(profile)):
        t += [((x1, a[0], a[1]), (x1, b[0], b[1]), (x1, c[0], c[1])), ((x0, a[0], a[1]), (x0, c[0], c[1]), (x0, b[0], b[1]))]
    vol = sum(q[0][0] * (q[1][1] * q[2][2] - q[1][2] * q[2][1]) - q[0][1] * (q[1][0] * q[2][2] - q[1][2] * q[2][0])
              + q[0][2] * (q[1][0] * q[2][1] - q[1][1] * q[2][0]) for q in t)
    if vol < 0:
        t = [(q[0], q[2], q[1]) for q in t]
    return t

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
