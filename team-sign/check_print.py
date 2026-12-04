"""Check a sliced team sign: did the slicer print every visible surface?

Slice cheese_n_mac_sign_6in.stl centred on the bed, then run:

    python check_print.py sign.gcode [bed_centre_x bed_centre_y] [--standing | --freestanding]

(the bed centre defaults to 125 105, the Prusa MK3S). It re-runs make_team_sign.py to
rebuild the design, reads every extrusion move in the G-code, and compares the
top surface of each height level (e.g. base 2.4 mm, trees 3.8 mm, letters 6.0 mm)
against the design. It reports the percentage printed and where anything was
missed, such as details too thin for the nozzle.
"""
import sys, math, re, os, runpy

flags = [a for a in sys.argv[1:] if a.startswith("--")]
pos = [a for a in sys.argv[1:] if not a.startswith("--")]
gcode = pos[0]
cx, cy = (float(pos[1]), float(pos[2])) if len(pos) > 2 else (125.0, 105.0)
name = "make_freestanding_sign.py" if "--freestanding" in flags else "make_team_sign.py"
script = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
sys.argv = [script] + [f for f in flags if f == "--standing"]   # --standing: the sign with the tab
G = runpy.run_path(script, run_name="sign")       # rebuilds the design masks (same seed, same result)
m1, m2, m3 = G["m1"], G["m2"], G["m3"]
NX, NY, RES, X0, Y0 = G["NX"], G["NY"], G["RES"], G["X0"], G["Y0"]
k, mx, my, W, Z1, Z2, Z3 = G["k"], G["mx"], G["my"], G["TARGET_W"], G["Z1"], G["Z2"], G["Z3"]
H = (max(G["ally"]) - my) * k

layers, cur, x, y = {}, None, 0.0, 0.0
for line in open(gcode):
    if line.startswith(";Z:"): cur = layers.setdefault(round(float(line[3:]), 2), [])
    if not line.startswith("G1"): continue
    d = dict((m.group(1), float(m.group(2))) for m in re.finditer(r"([XYZE])(-?[\d.]+)", line))
    nx_, ny_ = d.get("X", x), d.get("Y", y)
    if d.get("E", 0) > 0 and ("X" in d or "Y" in d) and cur is not None: cur.append((x, y, nx_, ny_))
    x, y = nx_, ny_

def to_design(gx, gy):
    return (gx - cx + W / 2) / k + mx, (gy - cy + H / 2) / k + my

def check(zl, region, label, r=0.24):
    cov = [bytearray(NX) for _ in range(NY)]
    for a, b, c, d in layers[zl]:
        (x1, y1), (x2, y2) = to_design(a, b), to_design(c, d)
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.05))
        for t in range(n + 1):
            px, py = x1 + (x2 - x1) * t / n, y1 + (y2 - y1) * t / n
            for j in range(max(0, int((py - r - Y0) / RES)), min(NY, int((py + r - Y0) / RES) + 1)):
                h = r * r - (Y0 + (j + 0.5) * RES - py) ** 2
                if h <= 0: continue
                h = math.sqrt(h)
                i0, i1 = max(0, int((px - h - X0) / RES)), min(NX - 1, int((px + h - X0) / RES))
                cov[j][i0:i1 + 1] = b"\x01" * (i1 - i0 + 1)
    e, cells, total, miss = 2, {}, 0, 0        # ignore the outer 0.2 mm (edge rounding)
    for j in range(e, NY - e):
        R = region[j]
        for i in range(e, NX - e):
            if R[i] and region[j - e][i] and region[j + e][i] and R[i - e] and R[i + e]:
                total += 1
                if not cov[j][i]:
                    miss += 1
                    key = (int((X0 + i * RES - mx) * k // 2), int((Y0 + j * RES - my) * k // 2))
                    cells[key] = cells.get(key, 0) + 1
    print(f"{label} (z={zl}): {100 * (1 - miss / max(total, 1)):.2f}% printed")
    for v, (gx, gy) in sorted(((v, c) for c, v in cells.items() if v >= 15), reverse=True)[:10]:
        print(f"    missed {v * RES * RES:.2f} mm^2 near x={gx * 2 + 1:.0f} y={gy * 2 + 1:.0f} mm")

OR = lambda *ms: [bytearray(max(t) for t in zip(*rows)) for rows in zip(*ms)]
SUB = lambda a, b: [bytearray(p & (1 - q) for p, q in zip(ra, rb)) for ra, rb in zip(a, b)]
zs = sorted(layers)
near = lambda z: min(zs, key=lambda q: abs(q - z))
print(f"\n{len(zs)} layers, top at z={zs[-1]}")
check(near(Z1), SUB(m1, OR(m2, m3)), "base/body top     ")
check(near(Z2), SUB(m2, m3), "trees/frame top   ")
check(near(Z3), m3, "letters/glow top  ")
