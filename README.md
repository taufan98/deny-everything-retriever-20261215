# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun](https://img.shields.io/badge/make.fun-bounty-7c5cff)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![Python](https://img.shields.io/badge/python-stdlib%20only-3776ab)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A deterministic program that draws one editorial cartoon: a golden retriever
sitting proudly in the middle of a sofa cushion that has well and truly
exploded — white stuffing everywhere, torn cushion flaps, crooked picture
frames, a wagging tail, and the unshakeable side-eye of a dog who is certain
nothing happened. A tuft of fluff on its head says otherwise.

## How it works

`main.py` uses only the Python standard library. The scene is built from
scanline-rasterised shapes (polygons, ellipses, Bézier strokes) on a 2x
supersampled canvas, box-downsampled to 1024x1024, and encoded as a PNG with
`zlib`/`struct`. No image assets, no network, no randomness beyond a fixed
seed — every run produces the identical file.

## Run

```sh
python3 main.py
```

Writes `entry.png` to `$MAKEFUN_OUTPUT_DIR` (falling back to `/output`).

## License

MIT — see [LICENSE](LICENSE).
