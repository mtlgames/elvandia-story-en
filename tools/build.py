"""Rebuild the supported DVD from its files, with no English edits yet."""
import filecmp
import subprocess
import tempfile
from pathlib import Path

import archives
import check_rom
from disc import DISC

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


def dvd_tool(name):
    folder = ROOT / "tools/mkps2iso"
    paths = [p for p in folder.rglob("*") if p.name in (name, name + ".exe")]
    if len(paths) != 1:
        raise FileNotFoundError(f"expected one {name} under {folder}, install mkps2iso v1.1.1")
    return paths[0]


def repack(data):
    counts = {}
    for name in (data / "subdir.hed").read_text(encoding="ascii").splitlines():
        hed = data / f"{name}.hed"
        dat = data / f"{name}.dat"
        entries = archives.unpack(hed.read_bytes(), dat.stat().st_size)
        fresh = dat.with_suffix(".new")
        with dat.open("rb") as src, fresh.open("wb") as dst:
            header = archives.pack(entries, src, dst)
        fresh.replace(dat)
        hed.write_bytes(header)
        counts[name] = sum(bool(e.stamp) for e in entries)
        print(f"{name}: rebuilt {counts[name]} files", flush=True)
    return counts


def fix_di_name(image):
    # UDF calls the end marker DI. ISO9660 adds a dot before the version.
    # mkps2iso 1.1.1 uses the UDF spelling for both, with a spare padding byte.
    with image.open("r+b") as f:
        pos = 261 * 2048 + 354  # root directory, DI record + 32
        f.seek(pos)
        current = f.read(6)
        if current == b"\x05DI.;1":
            return
        if current != b"\x04DI;1\0":
            raise ValueError(f"unexpected ISO9660 DI identifier: {current!r}")
        f.seek(pos)
        f.write(b"\x05DI.;1")


def build_identity(output):
    check_rom.check()
    dump, make = dvd_tool("dumps2iso"), dvd_tool("mkps2iso")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)
        subprocess.run([dump, "-q", "-l", "-o", "files", "-x", "layout.xml", DISC],
                       cwd=stage, check=True, stdin=subprocess.DEVNULL)
        counts = repack(stage / "files/data")
        image = stage / "rebuilt.iso"
        subprocess.run([make, "-q", "-o", image.name, "layout.xml"],
                       cwd=stage, check=True, stdin=subprocess.DEVNULL)
        fix_di_name(image)
        if not filecmp.cmp(DISC, image, shallow=False):
            raise ValueError("identity rebuild differs from the original disc")
        image.replace(output)
    print(f"{output}: {output.stat().st_size:,} bytes, identical to original")
    return counts


if __name__ == "__main__":
    build_identity(BUILD / "elvandia_en.iso")
