"""Write docs/home/hand.bin, the hand of the website: blood/hand.bin without what only VHI's own renderer needs.

    uv run --no-project --with numpy python tools/hand/web.py

The numbers of bones, bind poses, corners and triangles, then the same parts as in blood/hand.bin (see pack.py) up to the
corners, then the triangles as 16-bit numbers. No edges, and each triangle whole instead of in four.
"""

import pathlib
import struct

import numpy as np

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
full = (REPO / "blood/hand.bin").read_bytes()
bones, binds, corners, edges, triangles = struct.unpack("<5I", full[:20])
end = 20 + (bones + binds) * 52 + corners * 56
start = end + edges * 8
quarters = np.frombuffer(full[start : start + triangles * 12], "<u4").reshape(4, -1, 3)
whole = np.stack([quarters[k, :, k] for k in range(3)], 1)
assert whole.max() < corners
small = struct.pack("<4I", bones, binds, corners, len(whole)) + full[20:end] + whole.astype("<u2").tobytes()
(REPO / "docs/home/hand.bin").write_bytes(small)
print(len(small), "bytes")
