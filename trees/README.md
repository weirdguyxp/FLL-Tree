# Amazon Kapok Trees

3D-printable models of an Amazon **kapok tree** (*Ceiba pentandra*). The "Cheese n' Mac" FLL
team prints them to promote their charity drive, which raises money to fight deforestation
in the Amazon rainforest.

> Looking for the team name sign? It's a separate project in [`../team-sign/`](../team-sign/).

## Why a kapok tree?

The kapok is one of the giant "emergent" trees of the Amazon. It grows above the rest of
the canopy, can reach 60+ m (200 ft) tall, and is known for its huge fin-like buttress roots
and its wide, umbrella-shaped crown. Its size and shape make it easy to recognize, even as a
small model.

| Simple (no supports) | Realistic (needs supports) |
|---|---|
| ![Simple tree](images/simple_tree.jpg) | ![Realistic tree](images/realistic_tree.jpg) |

## Files

| File | What it is |
|---|---|
| `amazon_kapok_tree_2in.stl` | **Simple tree.** 2 in (50.8 mm) tall, about 37 × 34 mm. Prints **without supports**: every downward-facing surface is 45° or steeper. Good for printing lots of them quickly. |
| `amazon_kapok_tree_realistic_2in.stl` | **Realistic tree.** 2 in (50.8 mm) tall, about 53 × 52 mm. Branching limbs, layered leaf clumps, bark texture, buttress roots, surface roots and a liana vine. **Needs supports.** |
| `amazon_kapok_tree_realistic_2in.3mf` | PrusaSlicer project for the realistic tree (Prusa MK3S, 0.10 mm DETAIL, supports). |
| `make_tree.py` | Generator script for the simple tree. |
| `make_tree_realistic.py` | Generator script for the realistic tree. |

## How the trees are made

Both trees are built by plain Python scripts. They need **no extra packages** and write a
binary STL file next to themselves. The steps follow the parts of a real kapok:

1. **Base:** a round display base (simple) or an uneven forest-floor disc (realistic).
2. **Trunk:** a tube that tapers upward, with a flared foot and bark ridges or furrows.
   Each tube is made by stacking rings of points along a path and joining them into triangles.
3. **Buttress roots:** the kapok's famous blade-like fins around the foot of the trunk.
   The realistic tree also gets surface roots snaking across the ground.
4. **Branches:** main limbs spread out wide and then turn upward, forking into smaller
   branches. The realistic tree uses a random branching "growth" routine, so no two seeds
   grow the same tree.
5. **Canopy:** lumpy leaf clumps at the branch tips. In the simple tree, each clump has a
   45° cone underneath so it prints without supports.
6. **Extras (realistic):** a liana vine that spirals up the trunk.
7. **Scale and save:** the model is scaled to exactly 2 inches tall and written as an STL.

The models are made of overlapping solid pieces (trunk, roots, branches, leaf clumps).
Modern slicers merge these automatically. If yours complains, use its "repair" or "merge" option.

### Make your own trees

```
python make_tree.py
python make_tree_realistic.py        # default seed 24 (the best-balanced crown)
python make_tree_realistic.py 3      # any number grows a different tree
```

Each seed grows a different tree, which is handy for printing a whole forest.
Seeds 3, 24 and 29 have well-balanced crowns. Some others lean more and may tip over.

## Printing tips

To print a whole batch, open `../layout.3mf` in PrusaSlicer. It holds 22 simple trees and the
free-standing team sign on one MK3S plate (about 2 days 10 hours, 238 g of PLA). See the
[main README](../README.md#ready-made-print-plate-layout3mf).

**Simple tree**
- 0.2 mm layers, 15% infill, upright, no supports.
- The thinnest twigs are about 1.7 mm. If your printer struggles, scale up to 2.5 in.

**Realistic tree**
- Use **tree / organic supports** (PrusaSlicer, Cura, Bambu Studio and Orca all have them).
  They come off the leaf clumps much more easily. Overhang threshold: 45–50°.
- 0.10–0.16 mm layers to keep the bark and leaf detail, and print slowly.
- The finest parts (vine, smallest twigs) are about 0.85 mm. Scale to 2.5–3 in, or print in
  resin, for crisper detail.

**Finishing**
- Painting idea: brown trunk, green crown, then dry-brush a lighter green over the top of
  the canopy.
- For the BioGlow theme, try glow-in-the-dark filament or paint.
