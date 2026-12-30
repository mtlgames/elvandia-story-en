"""Small archive checks at commit time and a full DVD rebuild with -m dvd."""
import hashlib
import sys
import tempfile
from io import BytesIO
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import archives  # noqa: E402
import build  # noqa: E402


@pytest.mark.dvd
def test_identity():
    # Use the project's drive for staging. Never overwrite a translated build.
    build.BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build.BUILD) as tmp:
        image = Path(tmp) / "identity.iso"
        assert build.build_identity(image) == {
            "dmap": 6076, "modules": 12, "movie": 30, "sound": 283,
            "status": 358, "system": 18, "root": 1,
        }
        with image.open("rb") as f:
            assert hashlib.file_digest(f, "sha1").hexdigest() == "34c73a4259d87b899bfac23539e7053120e520eb"


def sample():
    record = archives.RECORD.pack
    hed = b"".join([
        record(2, 4, b"dmap", 0),
        record(0, 0, b"--DirEnd--", 0),
        record(0, 1, b"..", 0),
        record(0, 3, b"a.rtb", 123),
        record(0x4000, 2, b"b.rtb", 456),
        record(0, 0, b"--DirEnd--", 0),
    ])
    return hed, b"abc" + bytes(0x4000 - 3) + b"de" + bytes(0x4000 - 2)


def test_repack():
    hed, dat = sample()
    entries = archives.unpack(hed, len(dat))
    dest = BytesIO()
    assert archives.pack(entries, BytesIO(dat), dest) == hed
    assert dest.getvalue() == dat


def test_member_growth():
    hed, dat = sample()
    dest = BytesIO()
    data = b"x" * 0x4001
    new_hed = archives.pack(archives.unpack(hed, len(dat)), BytesIO(dat), dest, {"dmap/a.rtb": data})
    assert dest.getvalue() == data + bytes(0x3fff) + dat[0x4000:]
    assert archives.unpack(new_hed, 0xc000)[3:5] == [
        (0, len(data), "dmap/a.rtb", 123), (0x8000, 2, "dmap/b.rtb", 456),
    ]


def test_bad_extents():
    hed, dat = sample()
    with pytest.raises(ValueError, match="DAT size"):
        archives.unpack(hed, len(dat) - 1)
    with pytest.raises(ValueError, match="short DAT"):
        archives.pack(archives.unpack(hed, len(dat)), BytesIO(dat[:0x4000]), BytesIO())
    with pytest.raises(ValueError, match="unreachable"):
        archives.unpack(hed + hed, len(dat))
