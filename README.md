# Mochi in a Teacup — Cutest Cat Picture Showdown

[![make.fun bounty](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/algifarri/makefun-u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/algifarri/makefun-u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)

Entry for the [Cutest Cat Picture Showdown](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
bounty on make.fun — a single AI-generated (procedurally drawn) picture of a cat.

## The picture

**Mochi**, a cream kitten with big amber eyes, peeks out of an oversized teal
teacup on a wooden table. Her paws drape over the rim, her tail curls out
behind the cup, and the tea's steam rises and curls into little pink hearts.
A coral yarn ball sits beside the saucer with a loose thread, and a small
caption at the bottom reads *"MOCHI SAYS HI!"*.

The scene is built for the judge's brief: a cat as the whole point of the
frame, cute at a glance (big eyes, blush, tiny nose), a small story (a kitten
who climbed into a teacup far too small for her), warm light and colour, and
a fresh angle on the usual "cat in a box" pose.

## How it works

`main.py` is deterministic and stdlib-only (Python 3.13, no network, no
external dependencies). It rasterises the scene onto a 1024×1024 RGB canvas
with its own drawing primitives (ellipses, polygons, arcs, a tiny 5×7 bitmap
font) and writes a PNG with a hand-rolled encoder (`zlib` + `struct`).

```sh
python3 main.py        # writes /output/entry.png (or ./output/entry.png)
```

Output: one PNG, 1024×1024, ~30 KB — well inside the gate (≤ 1 MiB,
≤ 1024×1024).

## License

MIT — see [LICENSE](LICENSE).
