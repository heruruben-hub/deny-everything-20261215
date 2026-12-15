# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/heruruben-hub/deny-everything-20261215/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/heruruben-hub/deny-everything-20261215/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An editorial cartoon of a golden retriever sitting proudly in the middle of an exploded sofa cushion — torn coral fabric, ripped stitching, white stuffing drifted across the seat, arms, rug and still floating through the air, and a calm half-lidded expression that insists absolutely nothing has happened. A crooked picture frame and stuffing stuck to the dog's head, ear, cheek and paw complete the evidence.

The image is drawn entirely procedurally by `main.py` using only the Python standard library: a hand-written rasterizer (scanline polygons, ellipses, thick lines, arcs, dashed seams) rendered at 2× supersampling for anti-aliased edges, plus a hand-written PNG encoder (`zlib` + `struct`). No PIL or other third-party packages.

## Run

```bash
python3 main.py
```

Writes a 1024×1024 PNG (well under 1 MiB) to `/output/entry.png`, creating the directory if needed, with a fallback to `./entry.png` if `/output` is not writable.

Entered via make.fun — join with my referral: https://make.fun/r/kh6903y0
