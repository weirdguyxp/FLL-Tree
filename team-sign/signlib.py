"""Shared drawing, font and mesh code for the team sign scripts.

Shapes are painted into black-and-white masks on a 0.1 mm raster, traced into
smooth outlines (marching squares), triangulated (ear clipping, with holes) and
extruded into solid STL shells. Pure Python, no extra packages.

Call setup() first, then  `from signlib import *`  so the canvas values are current.
"""
import math, struct, zlib, operator

RES = 0.1
X0 = Y0 = 0.0
NX = NY = 0
ONE, ZERO = b"\x01", b"\x00"

def setup(x0, y0, nx, ny):
    """Set the canvas: lower-left corner (mm) and size in 0.1 mm pixels."""
    global X0, Y0, NX, NY
    X0, Y0, NX, NY = x0, y0, nx, ny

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

def nrm(t):
    u = (t[1][0]-t[0][0], t[1][1]-t[0][1], t[1][2]-t[0][2]); w = (t[2][0]-t[0][0], t[2][1]-t[0][1], t[2][2]-t[0][2])
    n = (u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]); L = math.sqrt(n[0]**2+n[1]**2+n[2]**2) or 1
    return (n[0]/L, n[1]/L, n[2]/L)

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

def bad_edges(shells):
    """Count edges that are not shared by exactly two triangles of the same shell (0 = watertight)."""
    bad = 0
    for s in shells:
        e = {}
        for t in s:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): e[(a, b)] = e.get((a, b), 0) + 1
        bad += sum(1 for (a, b), c in e.items() if c != 1 or e.get((b, a), 0) != 1)
    return bad

def solid(m, x, y, r):
    """True if the mask is filled everywhere within the square of half-size r around (x, y)."""
    if not (Y0 + r < y < Y0 + NY * RES - r and X0 + r < x < X0 + NX * RES - r): return False   # off the canvas
    for j in rows_between(y - r, y + r):
        for i in range(max(0, math.ceil(colf(x - r))), min(NX, math.floor(colf(x + r)) + 1)):
            if not m[j][i]: return False
    return True

def write_png(path, masks, cols, D=2):
    """Top-down preview: colour by the highest filled mask, with embossed lighting."""
    H = [[next((k + 1 for k in range(len(masks) - 1, -1, -1) if masks[k][j][i]), 0) for i in range(0, NX, D)]
         for j in range(0, NY, D)]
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
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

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
