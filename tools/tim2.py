"""TIM2 textures as the game stores them: one 8- or 4-bit picture with an RGBA32 palette (docs/re/graphics.md).

decode(data) -> RGBA image; encode(data, image) -> the same file with new pixels in the nearest of its own colours."""
import struct
from typing import NamedTuple

from PIL import Image

HEADER, PICTURE = 16, struct.Struct("<IIIHHBBBBHH")


class Parts(NamedTuple):
    w: int
    h: int
    colours: int
    pixels: int  # offsets in the file
    clut: int


def parts(data):
    if data[:4] != b"TIM2":
        raise ValueError("not a TIM2")
    _, clut_size, image_size, head, colours, _, _, _, kind, w, h = PICTURE.unpack_from(data, HEADER)
    if (kind, colours) not in ((5, 256), (4, 16)) or clut_size < 4 * colours or image_size < w * h * kind // 5 // (6 - kind):
        raise ValueError(f"unexpected TIM2: type {kind}, {colours} colours, {w}x{h}")
    return Parts(w, h, colours, HEADER + head, HEADER + head + image_size)


def swizzled(i, colours):
    """A 256-colour palette is stored in blocks of 32 with the middle two rows of 8 swapped (GS CSM1)."""
    if colours == 16:
        return i
    return i + 8 if i & 24 == 8 else i - 8 if i & 24 == 16 else i


def palette(data):
    """RGBA with alpha 0..255. 128 is opaque to the GS, but most of the game's text goes on to 255, twice as bright:
    those keep their own alpha, for clamping it at 128 drew the English at half the brightness."""
    t, out = parts(data), []
    for i in range(t.colours):
        at = t.clut + 4 * swizzled(i, t.colours)
        out.append(tuple(data[at:at + 4]))
    if max(c[3] for c in out) > 128:
        return out
    return [(r, g, b, a * 255 // 128) for r, g, b, a in out]


def decode(data):
    t, colours = parts(data), palette(data)
    if t.colours == 256:
        pixels = data[t.pixels:t.pixels + t.w * t.h]
    else:
        pixels = [p for b in data[t.pixels:t.pixels + t.w * t.h // 2] for p in (b & 15, b >> 4)]
    im = Image.new("RGBA", (t.w, t.h))
    im.putdata([colours[p] for p in pixels])
    return im


def encode(data, image):
    t = parts(data)
    if image.size != (t.w, t.h):
        raise ValueError(f"image is {image.size}, the texture {t.w}x{t.h}")
    table = palette(data)
    near = {}
    for r, g, b, a in set(image.convert("RGBA").getdata()):
        # by what shows: colour weighted by how opaque it is
        near[r, g, b, a] = min(range(t.colours), key=lambda i: 3 * 255 * 255 * (a - table[i][3]) ** 2 + sum(
            (c * a - d * table[i][3]) ** 2 for c, d in zip((r, g, b), table[i])))
    pixels = bytes(near[p] for p in image.convert("RGBA").getdata())
    if t.colours == 16:
        pixels = bytes(lo | hi << 4 for lo, hi in zip(pixels[::2], pixels[1::2]))
    return data[:t.pixels] + pixels + data[t.pixels + len(pixels):]
