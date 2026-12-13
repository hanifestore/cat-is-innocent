# One Image: The Cat Is Innocent

[![One Image: The Cat Is Innocent](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![Rank](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/hanifestore/cat-is-innocent/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![Reward](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/hanifestore/cat-is-innocent/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

An entry for the
[One Image: The Cat Is Innocent](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
bounty on [make.fun](https://make.fun), drawn by `main.py`.

> The cat sits bolt upright in a bow tie, one paw raised as if
> swearing an oath — and the raised paw is red with paint. A trail
> of red pawprints leads from the tipped-over paint can straight
> to the cat. Perfect alibi, obvious evidence.

One frame, one joke, no words: the eye follows can, pawprints, red
paw, and solves the crime in the same second it meets the blameless
stare.

## How it is drawn

`main.py` uses only the Python standard library: a small scanline
rasteriser (rects, ellipses, polygons, capsule lines) renders the scene
at 2048x2048, box-downscales it to 1024x1024 for clean edges, and a
hand-rolled PNG encoder writes the file. No packages, no network, no
external assets, fully deterministic.

## Run

```sh
python3 main.py
# writes /output/entry.png (1024x1024 PNG, under 1 MiB)
```

## Verify

```sh
python3 main.py && sha256sum /output/entry.png
python3 main.py && sha256sum /output/entry.png
# both runs must print the same hash
```
