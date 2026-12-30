# /// script
# dependencies = ["pillow", "shapely"]
# ///
"""Draws the logo, a hand with a second one right behind it, and writes every icon file.

    uv run tools/icon/make.py

Pictures of 32 pixels and less show a simpler drawing with thicker fingers.
"""
import io, math, pathlib, struct
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

REPO = pathlib.Path(__file__).resolve().parents[2]
BLUE, WHITE, PALE = "#3f6f8c", "#ffffff", "#9cc0d4"


def grow(shape, by):
    return shape.buffer(by, quad_segs=24)


def finger(x, y, degrees, length, width):
    a = math.radians(degrees)
    return grow(LineString([(x, y), (x + length * math.sin(a), y - length * math.cos(a))]), width / 2)


def hand(width):
    palm = grow(Polygon([(186, 316), (330, 316), (322, 404), (208, 404)]), 36)
    fingers = [
        finger(204, 380, -47, 164, width + 6), finger(186, 322, -15, 184, width), finger(236, 300, -4, 214, width),
        finger(288, 302, 7, 194, width), finger(334, 326, 19, 142, width - 4),
    ]
    return grow(grow(unary_union([palm, *fingers]), 5), -5)


def two_hands(small):
    """The pale hand and the white one, in the middle of a square of 512."""
    width, dx, dy, size, close, gap, smooth, least = (58, 92, -16, 424, 40, 24, 6, 5000) if small else (50, 84, -30, 376, 30, 14, 4, 500)
    front = hand(width)
    both = [front, affinity.translate(front, dx, dy)]
    x0, y0, x1, y1 = unary_union(both).bounds
    k = size / max(x1 - x0, y1 - y0)
    front, back = [affinity.affine_transform(s, [k, 0, 0, k, 256 - k * (x0 + x1) / 2, 256 - k * (y0 + y1) / 2]) for s in both]
    # The pale hand shows only outside the white one, not between its fingers.
    seen = grow(grow(back.difference(grow(grow(grow(front, close), -close), gap)), -smooth), smooth)
    return unary_union([p for p in getattr(seen, "geoms", [seen]) if p.area > least]), front


def layers(small, tile):
    back, front = two_hands(small)
    ground = grow(box(114, 114, 398, 398), 114) if tile else None
    return [(s, c) for s, c in ((ground, BLUE), (back, PALE), (front, WHITE)) if s is not None]


def picture(pixels, edge=0.0):
    """The icon as a picture. `edge` is the empty part on each side: Mac icons don't fill their square."""
    big = max(1, 2048 // pixels) * pixels
    image = Image.new("RGBA", (big, big), BLUE)
    alpha = Image.new("L", (big, big), 0)
    k, off = big * (1 - 2 * edge) / 512, big * edge
    for i, (shape, colour) in enumerate(layers(pixels <= 32, True)):
        for p in getattr(shape, "geoms", [shape]):
            points = [(x * k + off, y * k + off) for x, y in p.exterior.coords]
            ImageDraw.Draw(alpha if i == 0 else image).polygon(points, fill=255 if i == 0 else colour)
    image.putalpha(alpha)
    return image.resize((pixels, pixels), Image.LANCZOS)


def svg():
    parts = []
    for shape, colour in layers(False, True):
        d = "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p.simplify(0.05).exterior.coords[:-1]) + "Z" for p in getattr(shape, "geoms", [shape]))
        parts.append(f'<path fill="{colour}" d="{d}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">{"".join(parts)}</svg>\n'


def resource(ico):
    """The .ico as a Windows resource file, which the linker puts into the program as icon 1."""
    def entry(kind, name, flags, data):
        head = struct.pack("<IIHHHHIHHII", len(data), 32, 0xFFFF, kind, 0xFFFF, name, 0, flags, 1033, 0, 0)
        return head + data + b"\0" * (-len(data) % 4)
    count = struct.unpack_from("<H", ico, 4)[0]
    out, group = struct.pack("<IIHHHHIHHII", 0, 32, 0xFFFF, 0, 0xFFFF, 0, 0, 0, 0, 0, 0), ico[:6]
    for i in range(count):
        about, size, at = struct.unpack_from("<8sII", ico, 6 + 16 * i)
        out += entry(3, i + 1, 0x1010, ico[at:at + size])
        group += about + struct.pack("<IH", size, i + 1)
    return out + entry(14, 1, 0x1030, group)


def main():
    mac = [picture(n, 50 / 512) for n in (1024, 512, 256, 128, 64, 32)]
    mac[0].save(REPO / "blood/icon.icns", append_images=mac[1:])
    windows, file = [picture(n) for n in (256, 128, 64, 48, 40, 32, 24, 20, 16)], io.BytesIO()
    windows[0].save(file, "ICO", sizes=[p.size for p in windows], append_images=windows[1:])
    (REPO / "blood/icon.res").write_bytes(resource(file.getvalue()))
    (REPO / "docs/images/vhi-icon.svg").write_text(svg())
    for name in ("icon.png", "docs/images/vhi-icon.png"):
        picture(512).save(REPO / name, optimize=True)


if __name__ == "__main__":
    main()
