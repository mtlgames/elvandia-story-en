"""The dump listing is sane, and the disc in rom/ is the one the notes describe.
Quick by design (it runs at every commit): the full SHA-1 is checked by tools/check_rom.py, which the build calls."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "rom/Elvandia Story (Japan).iso"
SIZE = 3714514944


def test_listing_names_the_disc():
    lines = [x for x in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    assert [x.split(None, 1)[1] for x in lines] == [f"rom/{DISC.name}"]
    assert all(re.fullmatch(r"[0-9a-f]{40}  rom/.+", x) for x in lines)


@pytest.mark.skipif(not DISC.is_file(), reason="no dump in rom/")
def test_disc_is_slpm_66585():
    assert DISC.stat().st_size == SIZE
    with open(DISC, "rb") as f:
        f.seek(323 * 2048)
        assert f.read(2048).startswith(b"BOOT2 = cdrom0:\\SLPM_665.85;1")
