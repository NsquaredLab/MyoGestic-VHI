"""Compare pictures of the hands with the ones Godot drew: `python tests/pictures.py DIR [--inside]`.

DIR holds rest.png, fist.png, pinch.png and pointing.png. Exits 0 when all of them match.
Each half of the picture holds one hand and is judged on its own, so a missing hand fails.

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


def main(folder: str, inside: bool) -> int:
    bad = 0
    for name in ("rest", "fist", "pinch", "pointing"):
        saved = SAVED / f"{name}.png"
        old = load(saved)
        height, width = old.shape[:2]
        new = load(pathlib.Path(folder) / f"{name}.png", (width, height))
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
