# "Cheese n' Mac" Team Logo Sign

A 6-inch team name sign for the **Cheese n' Mac** FIRST LEGO League team. The team name
sits on a framed board in front of an Amazon rainforest, with glowing details for the
**BioGlow** season.

> Looking for the kapok tree models for the charity drive? They're a separate project in
> [`../trees/`](../trees/).

| Multi-color (optional filament changes) | One color |
|---|---|
| ![Team sign, multi-color](images/cheese_n_mac_sign_3d.jpg) | ![Team sign, one color](images/cheese_n_mac_sign_one_color.jpg) |

## What's on it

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
| `cheese_n_mac_sign_6in.stl` | **The sign.** Exactly 6 in (152.4 mm) wide, 78.8 mm tall, 6.0 mm thick. Prints flat with **no supports**. |
| `make_team_sign.py` | Generator script for the sign. |
| `check_print.py` | Test tool: checks a sliced G-code file against the design (see "How it was tested"). |
| `images/cheese_n_mac_sign.png` | Top-down preview of the three layers, made by the script. |
| `images/cheese_n_mac_sign_3d.jpg`, `images/cheese_n_mac_sign_one_color.jpg` | 3D views from `../preview.html`. |

## How the sign is designed

Unlike the trees, the sign is **not fully 3D**. It's a *relief* built from three flat height
levels stacked on a base. This is why it prints flat with no supports, and why it works on a
one-color printer: the steps between levels cast shadows that make the design stand out.

| Height | Level | What's at that height |
|---|---|---|
| 0 – 2.4 mm | Base | The board, plus an outline around the trees that holds everything together |
| up to 3.8 mm | Trees | Trees, bushes, vines, the board frame, and the outline around each letter |
| up to 6.0 mm | Letters / glow | The letters, mushrooms, shelf fungi and fireflies |

## How the sign is made

`make_team_sign.py` is plain Python with **no extra packages**. It runs in about a second:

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

The random parts (leaf positions, bushes, fireflies) come from a seed number, so the same seed
always gives exactly the same sign:

```
python make_team_sign.py         # the published sign (seed 7)
python make_team_sign.py 12      # same design, different leaf and firefly layout
```

To change the sizes, colors-by-height or text, edit the settings near the top of the script
(`TEAM`, `TARGET_W`, `Z1, Z2, Z3`).

## How it was tested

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

To repeat the test, slice the STL centred on the bed, export the G-code, and run:

```
python check_print.py sign.gcode            # MK3S bed centre (125, 105)
python check_print.py sign.gcode 110 110    # or give your bed centre
```

## Printing tips

**One-color printer (the normal way)**
- Load the STL and print it flat: 0.2 mm layers, 15% infill, 2–3 perimeters, **no supports**.
- The flat 6 × 3 in base needs good bed adhesion. Clean the sheet, and use a brim if the corners lift.

**BioGlow ideas with one color**
- Print the whole sign in **glow-in-the-dark PLA**, so all of it glows.
- Or print in green and dab glow or neon paint on the letters, mushrooms and fireflies.
- Glow filament is abrasive, so a hardened nozzle is best if you print a lot of it.

**Optional: color changes**
Many single-nozzle printers (including the Prusa MK3S) can pause for a manual filament swap.
In your slicer, add a color change at:
- **2.4 mm**: switch to leaf green (trees, frame, letter outlines)
- **3.8 mm**: switch to glow-in-the-dark (letters, mushrooms, fungi, fireflies)

With 0.2 mm layers, both changes fall exactly on a layer boundary. Charge the glow layer
under a bright light or a UV flashlight, then turn the lights off.
