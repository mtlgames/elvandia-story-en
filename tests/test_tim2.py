"""The texture codec keeps the game's own alpha: its text goes past the GS's opaque 128, up to 255 (twice as bright)."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import tim2  # noqa: E402


def texture(top):
    """16x16, every palette entry used once: one grey, alpha from 0 to `top`."""
    clut = b"".join(bytes((192, 192, 192, tim2.swizzled(i, 256) * top // 255)) for i in range(256))
    head = tim2.PICTURE.pack(48 + 256 + len(clut), len(clut), 256, 48, 256, 0, 1, 3, 5, 16, 16)
    return b"TIM2" + bytes(12) + head + bytes(48 - len(head)) + bytes(range(256)) + clut


@pytest.mark.parametrize("top", [255, 128])
def test_redrawing_nothing_keeps_every_alpha(top):
    data = texture(top)
    t = tim2.parts(data)

    def alphas(d):
        return [d[t.clut + 4 * tim2.swizzled(p, 256) + 3] for p in d[t.pixels:t.clut]]
    assert struct.unpack_from("<I", data, 16)[0] == len(data) - 16
    assert max(alphas(data)) == top
    assert alphas(tim2.encode(data, tim2.decode(data))) == alphas(data)
