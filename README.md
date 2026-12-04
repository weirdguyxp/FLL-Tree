# FLL Tree: 3D-Printable Amazon Rainforest Trees

3D-printable models of an Amazon **kapok tree** (*Ceiba pentandra*), made by a
FIRST LEGO League team for the **BioGlow** season. The team prints the trees to
promote a charity drive that raises money to fight deforestation in the Amazon
rainforest.

The kapok is one of the giant "emergent" trees of the Amazon. It grows above
the rest of the canopy, can reach 60+ m (200 ft) tall, and is known for its huge
fin-like buttress roots and wide, umbrella-shaped crown.

| Simple (no supports) | Realistic (needs supports) |
|---|---|
| ![Simple tree](images/simple_tree.jpg) | ![Realistic tree](images/realistic_tree.jpg) |

## Files

| File | What it is |
|---|---|
| `amazon_kapok_tree_2in.stl` | **Simple tree.** 2 in (50.8 mm) tall, about 37 × 34 mm. Prints **without supports**: every downward-facing surface is 45° or steeper. |
| `amazon_kapok_tree_realistic_2in.stl` | **Realistic tree.** 2 in (50.8 mm) tall, about 53 × 52 mm. Branching limbs, layered leaf clumps, bark texture, buttress roots, surface roots and a liana vine. **Needs supports.** |
| `amazon_kapok_tree_realistic_2in.3mf` | PrusaSlicer project for the realistic tree (MK3, 0.10 mm DETAIL, supports). |
| `make_tree.py` | Generator script for the simple tree. |
| `make_tree_realistic.py` | Generator script for the realistic tree. |
| `preview.html` | Spin-around 3D viewer (needs a local web server, see below). |

## Printing tips

**Simple tree**
- 0.2 mm layers, 15% infill, upright, no supports.
- The thinnest twigs are about 1.7 mm. If your printer struggles, scale up to 2.5 in.

**Realistic tree**
- Use **tree / organic supports** (PrusaSlicer, Cura, Bambu Studio and Orca all
  have them). They come off the leaf clumps much more easily. Overhang threshold: 45–50°.
- 0.10–0.16 mm layers to keep the bark and leaf detail, and print slowly.
- The finest parts (vine, smallest twigs) are about 0.85 mm. Scale to 2.5–3 in, or
  print in resin, for crisper detail.
- Painting idea: brown trunk, green crown, then dry-brush a lighter green over the
  top of the canopy. For the BioGlow theme, try glow-in-the-dark filament or paint.

Both models are made of overlapping solid pieces. Modern slicers merge them
automatically. If yours complains, use its "repair" or "merge" option.

## Make your own trees

The scripts are plain Python 3 with **no extra packages needed**:

```
python make_tree.py
python make_tree_realistic.py        # default seed 24 (the best-balanced crown)
python make_tree_realistic.py 3      # any number gives a different tree
```

Each seed grows a different tree, which is handy for printing a whole forest.
Seeds 3, 24 and 29 have well-balanced crowns. Some others lean more and may tip over.

To use the 3D viewer, run `python -m http.server` in this folder and open
<http://localhost:8000/preview.html>. Add `?f=amazon_kapok_tree_realistic_2in.stl`
to view the realistic tree.
