"""Compare pictures of the hands with the ones Godot drew: `python tests/pictures.py DIR [--inside]`.

DIR holds rest.png, fist.png, pinch.png and pointing.png. Exits 0 when all of them match.
Each half of the picture holds one hand and is judged on its own, so a missing hand fails.
A hole of a single pixel inside a hand fails too.

`--inside` leaves out 2 pixels along both outlines. Linux needs it: Blood doesn't smooth them there.
"""

import pathlib
import sys

import numpy as np
from PIL import Image

SAVED = pathlib.Path(__file__).resolve().parent / "pictures"


def load(path: pathlib.Path, size: tuple[int, int] | None = None) -> np.ndarray:
    image = Image.open(path).convert("RGB")
    if size and image.size != size:
        image = image.resize(size, Image.LANCZOS)
    return np.asarray(image).astype(int)


def band(hand: np.ndarray) -> np.ndarray:
    """The pixels at most 2 away from the outline."""
    grown, shrunk = hand, hand
    for _ in range(2):
        g, k = np.pad(grown, 1), np.pad(shrunk, 1, constant_values=True)
        grown = g[1:-1, 1:-1] | g[:-2, 1:-1] | g[2:, 1:-1] | g[1:-1, :-2] | g[1:-1, 2:]
        shrunk = k[1:-1, 1:-1] & k[:-2, 1:-1] & k[2:, 1:-1] & k[1:-1, :-2] & k[1:-1, 2:]
    return grown & ~shrunk


def judge(old: np.ndarray, new: np.ndarray, inside: bool) -> tuple[float, float, float]:
    """How much the outlines overlap, the typical colour error, and the share far off."""
    a, b = (np.abs(x - x[5, 5]).max(2) > 12 for x in (old, new))
    if inside:
        rest = ~(band(a) | band(b))
        a, b = a & rest, b & rest
    both = a & b
    if not both.any():
        return 0.0, 255.0, 1.0
    off = np.abs(old - new).max(2)[both]
    return both.sum() / (a | b).sum(), float(np.median(off)), float((off > 30).mean())


def holes(image: np.ndarray) -> int:
    """Single pixels where the background shows through a hand."""
    off = np.abs(image - image[5, 5]).max(2)
    # Above 30 leaves out the smoothed pixels of an outline.
    hand = np.pad(off > 30, 1)
    around = hand[:-2, 1:-1] & hand[2:, 1:-1] & hand[1:-1, :-2] & hand[1:-1, 2:]
    return int((around & (off <= 12)).sum())


def main(folder: str, inside: bool) -> int:
    bad = 0
    for name in ("rest", "fist", "pinch", "pointing"):
        saved = SAVED / f"{name}.png"
        old = load(saved)
        height, width = old.shape[:2]
        path = pathlib.Path(folder) / f"{name}.png"
        new = load(path, (width, height))
        if found := holes(load(path)):
            bad += 1
            print(f"BAD {name:8} {found} holes")
        for side, half in (("left", np.s_[:, : width // 2]), ("right", np.s_[:, width // 2 :])):
            overlap, typical, far = judge(old[half], new[half], inside)
            ok = overlap >= 0.998 and typical <= 2 and far <= 0.005
            bad += not ok
            print(
                f"{'ok ' if ok else 'BAD'} {name:8} {side:5} outline {overlap:.4f}, "
                f"typical {typical:.0f} of 255, far off {far:.2%}"
            )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], "--inside" in sys.argv))
