"""hand.json -> hand.bin, which the program loads, and bones.bin, which its tests compare with.

python pack.py hand.json HAND.bin BONES.bin

hand.bin, little-endian 32-bit numbers:
  counts      bones, binds, vertices, edges, triangles
  bones       parent (0xffffffff for none), rest pose as 3 rows of 4
  binds       bone, 3 rows of 4
  vertices    x y z of each, then the normals, then 4 binds and 4 weights of each
  edges       the 2 vertices of each. Their middles are the vertices after the last one
  triangles   3 corners of each. Every triangle of the model is split in 4, so that sorting them by
              depth looks right
  neighbours  the triangle across the sides ab, bc and ca of each, 0xffffffff for none

bones.bin: number of poses and of bones, then for each pose the 9 standard values and each bone's place
in the model as 3 rows of 4.
"""

import json
import sys

import numpy as np


def matrix(a: list[float]) -> np.ndarray:
    """Godot's 3 columns and place as 3 rows of 4."""
    return np.array(a, dtype=float).reshape(4, 3).T


def floats(a) -> bytes:
    return np.asarray(a).astype("<f4").tobytes()


def ints(a) -> bytes:
    return np.asarray(a).astype("<u4").tobytes()


def split(corners: np.ndarray, vertices: int) -> tuple[np.ndarray, np.ndarray]:
    """Every triangle in 4. Returns the edges to halve and the new triangles."""
    sides = np.concatenate([corners[:, [0, 1]], corners[:, [1, 2]], corners[:, [2, 0]]])
    edges, which = np.unique(np.sort(sides, 1), axis=0, return_inverse=True)
    ab, bc, ca = which.reshape(3, -1) + vertices
    a, b, c = corners.T
    parts = ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))
    return edges, np.concatenate([np.stack(p, 1) for p in parts])


def neighbours(triangles: np.ndarray, places: np.ndarray) -> np.ndarray:
    """By place, because a vertex is there twice where its normal jumps."""
    _, weld = np.unique(np.round(places, 6), axis=0, return_inverse=True)
    sides: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for t, corner in enumerate(weld.ravel()[triangles]):
        for k in range(3):
            side = tuple(sorted((corner[k], corner[(k + 1) % 3])))
            sides.setdefault(side, []).append((t, k))
    out = np.full(triangles.shape, 0xFFFFFFFF, dtype=np.int64)
    for found in sides.values():
        if len(found) == 2:
            (t, k), (s, j) = found
            out[t, k], out[s, j] = s, t
    return out


def main(source: str, hand: str, bones: str) -> None:
    h = json.load(open(source))
    vertices = np.array(h["vertex"]).reshape(-1, 3)
    weights = np.array(h["weight"]).reshape(-1, 4)
    edges, triangles = split(np.array(h["index"]).reshape(-1, 3), len(vertices))
    places = np.concatenate([vertices, vertices[edges].mean(1)])
    out = ints([len(h["bones"]), len(h["binds"]), len(vertices), len(edges), len(triangles)])
    for b in h["bones"]:
        out += ints([b["parent"] if b["parent"] >= 0 else 0xFFFFFFFF]) + floats(matrix(b["rest"]))
    for b in h["binds"]:
        out += ints([b["bone"]]) + floats(matrix(b["pose"]))
    out += floats(vertices) + floats(h["normal"]) + ints(h["joint"])
    out += floats(weights / weights.sum(1, keepdims=True))
    out += ints(edges) + ints(triangles) + ints(neighbours(triangles, places))
    open(hand, "wb").write(out)

    out = ints([len(h["poses"]), len(h["bones"])])
    for p in h["poses"].values():
        out += floats(p["standard"]) + b"".join(floats(matrix(m)) for m in p["globals"])
    open(bones, "wb").write(out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
