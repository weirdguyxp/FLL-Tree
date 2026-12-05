# "Cheese n' Mac" Team Logo Sign

A 6-inch team name sign for the **Cheese n' Mac** FIRST LEGO League team. The team name
sits on a framed board in front of an Amazon rainforest, with glowing details for the
**BioGlow** season.

> Looking for the kapok tree models for the charity drive? They're a separate project in
> [`../trees/`](../trees/).

There are three versions:

- **Flat:** a plaque to lay on a table or stick on a poster board.
- **Standing:** the same sign with a tab along the bottom, which slots into a separate
  forest-floor stand so it stands upright.
- **Free-standing:** a completely different, one-piece design that stands up on its own,
  with no base or stand. See [Free-standing sign](#free-standing-sign-new-design) below.

| Version | Files to print | Parts | Print time / PLA |
|---|---|---|---|
| Flat | `cheese_n_mac_sign_6in.stl` | 1 | about 3 h 50 min, 38 g |
| Standing | `cheese_n_mac_sign_standing_6in.stl` + `cheese_n_mac_sign_stand.stl` | 2 | about 6 h 20 min, 74 g |
| Free-standing | `cheese_n_mac_freestanding_6in.stl` | 1 | about 7 h 30 min, 77 g |

| Flat, multi-color (optional filament changes) | Flat, one color | Standing (sign + stand) |
|---|---|---|
| ![Team sign, multi-color](images/cheese_n_mac_sign_3d.jpg) | ![Team sign, one color](images/cheese_n_mac_sign_one_color.jpg) | ![Standing team sign](images/cheese_n_mac_standing.jpg) |

## What's on the flat and standing sign

- **The team name** in Cooper Black, a chunky, bubbly font that suits a cheesy name. The
  letters are about 138 mm wide and raised highest, with an outline around each letter.
- **The rainforest:** three kapok trees, matching the tree models in `../trees/`, with flared trunks and
  umbrella-shaped crowns. There's also a palm at each end, two hanging liana vines, and
  undergrowth along the forest floor.
- **BioGlow details:** glowing mushrooms in the undergrowth, glowing shelf fungi on the big
  trunk, and fireflies resting on the leaves.

## Files

| File | What it is |
|---|---|
| `cheese_n_mac_sign_6in.stl` | **Flat sign.** Exactly 6 in (152.4 mm) wide, 78.8 mm tall, 6.0 mm thick. Prints flat with **no supports**. |
| `cheese_n_mac_sign_standing_6in.stl` | **Standing sign.** The same sign plus a 112 × 7 mm tab under the board, 3.8 mm thick (85.8 mm tall overall). Prints flat with **no supports**. |
| `cheese_n_mac_sign_stand.stl` | **Stand** for the standing sign. 152.4 × 34 × 12 mm forest-floor block with a slot that leans the sign back 8°. Prints flat, slot facing up, **no supports**. |
| `cheese_n_mac_freestanding_6in.stl` | **Free-standing sign** (new design). 152.4 mm wide, 96.7 mm tall, 15.2 mm deep. Prints lying on its back, **no supports**, then stands on its own. |
| `make_team_sign.py` | Generator script for the flat and standing sign. |
| `make_freestanding_sign.py` | Generator script for the free-standing sign. |
| `signlib.py` | Shared code used by both scripts: drawing shapes, reading the font, tracing outlines and building the 3D mesh. |
| `check_print.py` | Test tool: checks a sliced G-code file against the design (see "How it was tested"). |
| `images/cheese_n_mac_sign.png` | Top-down preview of the three layers, made by the script. |
| `images/cheese_n_mac_sign_standing.png` | Top-down preview of the standing sign (shows the tab). |
| `images/cheese_n_mac_sign_3d.jpg`, `images/cheese_n_mac_sign_one_color.jpg`, `images/cheese_n_mac_standing.jpg` | 3D views from `../preview.html`. |
| `images/cheese_n_mac_standing_assembled.stl` | **Picture only, don't print.** The sign standing in its stand, colored by part, for the 3D viewer. |
| `images/cheese_n_mac_freestanding.png`, `images/cheese_n_mac_freestanding.jpg` | Top-down and 3D previews of the free-standing sign. |
| `images/cheese_n_mac_freestanding_view.stl` | **Picture only, don't print.** The free-standing sign upright and colored by level, for the 3D viewer. |

## Flat and standing sign

### How the sign is designed

Unlike the trees, the sign is **not fully 3D**. It's a *relief* built from three flat height
levels stacked on a base. This is why it prints flat with no supports, and why it works on a
one-color printer: the steps between levels cast shadows that make the design stand out.

| Height | Level | What's at that height |
|---|---|---|
| 0 – 2.4 mm | Base | The board, plus an outline around the trees that holds everything together |
| up to 3.8 mm | Trees | Trees, bushes, vines, the board frame, and the outline around each letter |
| up to 6.0 mm | Letters / glow | The letters, mushrooms, shelf fungi and fireflies |

### How the sign is made

`make_team_sign.py` is plain Python with **no extra packages**. It runs in about a second:

The shared steps (drawing, tracing and meshing) live in `signlib.py`.

1. **Read the font.** A small built-in TrueType reader loads the letter outlines from Cooper Black
   (`C:\Windows\Fonts\COOPBL.TTF`, which comes with Windows). It applies the font's
   letter spacing and scales the name to fit the board.
2. **Draw the picture.** Every shape is "painted" onto three black-and-white images (one per
   height level) at 0.1 mm per pixel. The trees are built from trunk outlines, curved branch
   strokes and lots of overlapping leaf circles. A thin groove is cut around each leaf circle so
   the clumps stand apart. The base level gets slightly fattened copies of the trees, so
   everything sits on a solid backing.
3. **Trace the outlines.** Each image is traced into smooth outlines with the "marching
   squares" method. The outlines are then smoothed and simplified, and leftover specks too
   small to print are thrown away.
4. **Make it 3D.** Each outline is filled with triangles (including holes, like the inside of
   an "e"). It's then raised straight up to its level's height, giving three overlapping solid
   layers that your slicer merges.
5. **Check and save.** The script scales the sign to exactly 6 inches wide and checks that it's
   one connected piece with a watertight mesh. Then it writes the STL and the preview PNG.

### The standing version

Printing the sign upright would need lots of supports (the tree crowns hang out over open
sky). Instead, both parts print flat, and the sign slots into the stand:

1. With `--standing`, the script draws the same picture with the same seed, so the art is identical.
   It also adds a rounded **tab** under the board: 112 mm long, 7 mm tall, and 3.8 mm thick
   (the height of the tree level).
2. It then builds the **stand** from solid blocks swept along its length. The blocks are a body
   with chamfered top edges and a slot cut into it, plus end pieces that close the slot's ends,
   and a row of little root bumps along the front edge.
3. The slot is **4.15 mm wide** (3.8 mm tab + 0.35 mm clearance), **7.6 mm deep** (the tab sits
   0.6 mm clear of the bottom, so the board rests on top of the stand) and 113 mm long. It
   **leans back 8°** so the sign is easy to read from the front. The slot sits slightly behind
   the middle of the stand, so the leaning sign stays balanced.
4. The script also writes a colored, assembled preview STL for the 3D viewer.

```
python make_team_sign.py --standing     # writes the standing sign, the stand and the preview
```

The random parts (leaf positions, bushes, fireflies) come from a seed number, so the same seed
always gives exactly the same sign:

```
python make_team_sign.py         # the published sign (seed 7)
python make_team_sign.py 12      # same design, different leaf and firefly layout
```

To change the sizes, colors-by-height or text, edit the settings near the top of the script
(`TEAM`, `TARGET_W`, `Z1, Z2, Z3`). For the standing version, `TAB_H` and `LEAN` set the tab height
and lean angle, and `FIT` (in the stand section) sets the slot clearance.

### How it was tested

The sign was sliced in **PrusaSlicer 2.9** with the Prusa MK3S profile (0.4 mm nozzle, 0.2 mm
layers, 15% infill, 2 perimeters, no supports):

- It slices cleanly into 30 layers, about **3 h 50 min and 38 g** of PLA.
- `check_print.py` compared the G-code's extrusion paths with the design at each level:

  | Surface | Printed |
  |---|---|
  | Base top (2.4 mm) | 100.0% |
  | Trees and frame top (3.8 mm) | 99.65% |
  | Letters and glow details top (6.0 mm) | 99.8% |

  The misses are a few specks under 0.5 mm² between leaf grooves. An earlier version lost the
  thin palm-frond tips, so those were thickened. The letters were also raised from 5.2 to 6.0 mm
  so they read better in one color.

The **standing version** was sliced the same way:

| Part | Time | PLA | Result |
|---|---|---|---|
| Standing sign | about 4 h 5 min | 41 g | 100% / 99.7% / 99.8% of the base / trees / letters surfaces printed |
| Stand | about 2 h 15 min | 33 g | slices cleanly, no supports. The G-code leaves a **4.15 mm** opening for the 3.8 mm tab at every height. |

To repeat the test (for any version), slice the STL centred on the bed, export the G-code, and run:

```
python check_print.py sign.gcode                       # flat sign, MK3S bed centre (125, 105)
python check_print.py sign.gcode 110 110               # or give your bed centre
python check_print.py standing.gcode --standing        # the standing sign
python check_print.py free.gcode --freestanding        # the free-standing sign
```

### Printing tips

**One-color printer (the normal way)**
- Load the STL and print it flat: 0.2 mm layers, 15% infill, 2–3 perimeters, **no supports**.
- The flat 6 × 3 in base needs good bed adhesion. Clean the sheet, and use a brim if the corners lift.

**Standing version**
- Print the standing sign and the stand separately, both flat as they load, with no supports.
  15–20% infill is plenty for the stand.
- Push the tab into the slot. It's a snug fit, about 0.17 mm clearance per side.
  - Too tight: sand the tab faces lightly. Or open `make_team_sign.py`, raise `FIT = 0.35` (the
    total slot clearance in mm) to `0.5`, and run `python make_team_sign.py --standing` to make a new stand.
  - Too loose: add a drop of glue.
- The stand also looks good in a different color from the sign, such as brown for the forest floor.

## Free-standing sign (new design)

![Free-standing team sign](images/cheese_n_mac_freestanding.jpg)

A one-piece sign that **stands up by itself**, with no base, stand or glue. It's a new design,
not a variation of the flat sign:

- **The name** is stacked in two rows, "Cheese" over "n' Mac", in **Snap ITC**, a chunky,
  playful font that comes with Windows. The letters stand out at the front, with an outline
  and a chunky silhouette behind them.
- **A fallen mossy log** runs along the bottom, with bark grooves and a cut end showing tree
  rings. Its flat underside is what the sign stands on.
- **Two kapok trees** grow from the ends of the log. Their limbs meet in an **arch of pointed
  rainforest leaves** over the name, each leaf with a midrib groove.
- **Monstera leaves** (heart-shaped, with slits and holes) sit beside the bottom row.
- **BioGlow:** glowing mushrooms on the log and fireflies resting on the leaves.

### How it stands up

Instead of a thin plate, the sign is a **thick silhouette**: the whole shape is 12 mm deep,
and the relief on the front adds up to 15.2 mm.

| Depth (lying on its back) | Level | What's there |
|---|---|---|
| 0 – 12.0 mm | Body | The whole silhouette. This depth is what lets it stand. |
| up to 13.6 mm | Mid relief | The log, trees, leaves, monstera, and the outline around the letters |
| up to 15.2 mm | Top relief | The letters, mushrooms and fireflies |

The script clips everything below the log, so the foot is perfectly flat: 148.6 × 13.6 mm.
It then works out the **centre of mass** of the standing sign, 40.8 mm up and 6.8 mm from
the back. That means it only tips over if it's tilted more than about **9.5°** backward or
forward, which is plenty for a table or shelf.

### How it's made

`make_freestanding_sign.py` uses the same steps as the flat sign (from `signlib.py`). It
paints shapes onto three masks, traces them into outlines, and builds solid layers.

The trees are built in a new way, though:
- **Kapok limbs** follow a curved arch between the two trunks.
- **Leaf fans:** pointed leaves are spread out along the arch, facing outwards. A few more
  hang down under the arch.
- **Depth effect:** each leaf has a small groove around it, so overlapping leaves look layered.

```
python make_freestanding_sign.py        # the published sign (seed 5)
python make_freestanding_sign.py 9      # same design, different leaf and firefly layout
```

The settings near the top of the script control the text (`ROWS`), font, width and depths
(`Z1, Z2, Z3`). It also writes an upright, colored copy for the 3D viewer:
<http://localhost:8000/preview.html?f=team-sign/images/cheese_n_mac_freestanding_view.stl&stand=1>

### How it was tested

Sliced in PrusaSlicer 2.9, Prusa MK3S profile, 0.2 mm layers, 15% infill, 2 perimeters, no supports:

- It slices cleanly into 76 layers, about **7 h 30 min and 77 g** of PLA.
- `check_print.py --freestanding` results:

  | Surface | Printed |
  |---|---|
  | Body top (12.0 mm) | 99.96% |
  | Log, trees and leaves top (13.6 mm) | 99.35% |
  | Letters and glow details top (15.2 mm) | 99.96% |

  The misses are tiny leaf tips, each under 0.5 mm².
- One connected piece with a watertight mesh, checked by the script.

### Printing tips

The ready-made plate `../layout.3mf` prints this sign with 22 kapok trees. See the
[main README](../README.md#ready-made-print-plate-layout3mf).

- Print it **lying on its back**, as it loads. No supports are needed.
- To save time and filament, use **10% infill**. The thick body is still strong. If you want
  it heavier and steadier, use 20% or more.
- Stand it on the flat bottom of the log. If your table wobbles, a small blob of putty under
  the log helps.
- The glow and color-change ideas below work here too. For filament changes, change color
  at **12.0 mm** (green) and **13.6 mm** (glow).

## Ideas for every version

**BioGlow ideas with one color**
- Print the whole sign in **glow-in-the-dark PLA**, so all of it glows.
- Or print in green and dab glow or neon paint on the letters, mushrooms and fireflies.
- Glow filament is abrasive, so a hardened nozzle is best if you print a lot of it.

**Optional: color changes**
Many single-nozzle printers (including the Prusa MK3S) can pause for a manual filament swap.
In your slicer, add a color change at (for the flat and standing sign; the free-standing heights are above):
- **2.4 mm**: switch to leaf green (trees, frame, letter outlines)
- **3.8 mm**: switch to glow-in-the-dark (letters, mushrooms, fungi, fireflies)

With 0.2 mm layers, both changes fall exactly on a layer boundary. Charge the glow layer
under a bright light or a UV flashlight, then turn the lights off.
