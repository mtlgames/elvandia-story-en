"""Build the English disc: python -X utf8 tools/build.py [--marker | --identity] [-o ISO]

--marker    every line shows its own id instead of a translation (docs/re/text.md)
--identity  unpack and repack with no edits, compared byte for byte with the original
The unpacked original stays in build/stage (3.5 GB, made once); only the edited archives are written again."""
import argparse
import filecmp
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import archives
import check_rom
import extract
import fit
import font
import gfx
import insert
import marker
import movies
from disc import DISC

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
STAGE = BUILD / "stage"
SECTOR = 2048


def dvd_tool(name):
    folder = ROOT / "tools/mkps2iso"
    paths = [p for p in folder.rglob("*") if p.name in (name, name + ".exe")]
    if len(paths) != 1:
        raise FileNotFoundError(f"expected one {name} under {folder}, install mkps2iso v1.1.1")
    return paths[0]


def dump(stage):
    subprocess.run([dvd_tool("dumps2iso"), "-q", "-l", "-o", "files", "-x", "layout.xml", DISC],
                   cwd=stage, check=True, stdin=subprocess.DEVNULL)


def make_image(stage, layout, image):
    subprocess.run([dvd_tool("mkps2iso"), "-y", "-q", "-o", image.name, layout],
                   cwd=stage, check=True, stdin=subprocess.DEVNULL)
    fix_di_name(image)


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
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)
        dump(stage)
        counts = repack(stage / "files/data")
        image = stage / "rebuilt.iso"
        make_image(stage, "layout.xml", image)
        if not filecmp.cmp(DISC, image, shallow=False):
            raise ValueError("identity rebuild differs from the original disc")
        image.replace(output)
    print(f"{output}: {output.stat().st_size:,} bytes, identical to original")
    return counts


def staged():
    """The unpacked original in build/stage, dumped on first use."""
    done = STAGE / "complete"
    if not done.exists():
        shutil.rmtree(STAGE, ignore_errors=True)
        STAGE.mkdir(parents=True)
        dump(STAGE)
        done.touch()
    return STAGE


def members(data, archive, names):
    """{path: bytes} of the archive members whose path passes names()."""
    hed, dat = data / f"{archive}.hed", data / f"{archive}.dat"
    out = {}
    with dat.open("rb") as f:
        for e in archives.unpack(hed.read_bytes(), dat.stat().st_size):
            if e.stamp and names(e.path):
                f.seek(e.offset)
                out[e.path] = f.read(e.size)
    return out


def edited(data, text):
    """{file on the disc: new content}, archives as {member: content}."""
    elf = (data.parent / "slpm_665.85").read_bytes()
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        out = insert.hooked(elf, tmp)
    entries = json.loads((extract.SCRIPT / "elf.json").read_text(encoding="utf-8"))
    where = insert.put_strings(elf, out, entries, text)
    if text is english:
        captions, at = movies.table(), insert.CAPTIONS - insert.SEG + insert.SEG_OFF
        out[at:at + len(captions)] = captions
    names = {extract.encode(e["jp"]): e
             for e in json.loads((extract.SCRIPT / "names.json").read_text(encoding="utf-8"))}
    scripts = {}
    for path, old in members(data, "dmap", lambda p: p.endswith(".rtb")).items():
        stem = path.rsplit("/", 1)[1][:-4]
        source = extract.SCRIPT / "rtb" / f"{stem}.json"
        lines = json.loads(source.read_text(encoding="utf-8")) if source.exists() else []
        new = insert.put_script(stem, old, lines, names, text)
        if new != old:
            scripts[path] = new
    print(f"scripts: {len(scripts)} files changed")
    fonts = members(data, "system", lambda p: p in ("system/eng.dat", "system/eng_pro.dat"))
    eng, widths = font.build(fonts["system/eng.dat"], fonts["system/eng_pro.dat"])
    return bytes(out), {"dmap": scripts, "system": {"system/eng.dat": eng, "system/eng_pro.dat": widths}}, where


def relocated(layout, sources):
    """layout.xml reading the edited files from edit/, with free LBAs: the gap before STATUS.DAT takes up the growth."""
    for name in sources:
        layout, n = re.subn(rf'source="files/{re.escape(name)}"', f'source="edit/{name}"', layout)
        if n != 1:
            raise ValueError(f"{name}: {n} entries in layout.xml")
    layout = re.sub(r'(<(?:file|dummy) [^>]*?) offs="\d+"', r"\1", layout)
    growth = sum(-(-(STAGE / "edit" / n).stat().st_size // SECTOR) + (STAGE / "files" / n).stat().st_size // -SECTOR
                 for n in sources if not n.endswith(".dat"))
    layout, n = re.subn(r'<dummy sectors="696631"', f'<dummy sectors="{696631 - growth}"', layout)
    if n != 1:
        raise ValueError("no 696631-sector gap in layout.xml")
    return layout


def build(output, text):
    check_rom.check()
    stage = staged()
    data, edit = stage / "files/data", stage / "edit"
    shutil.rmtree(edit, ignore_errors=True)
    (edit / "data").mkdir(parents=True)
    elf, packs, where = edited(data, text)
    if text is english:
        for name in ("dmap", "status"):
            packs.setdefault(name, {}).update(gfx.textures(members(data, name, gfx.wanted)))
        print(f"pictures: {sum(p.endswith('.tm2') for pack in packs.values() for p in pack)} redrawn")
    (edit / "slpm_665.85").write_bytes(elf)
    sources = ["slpm_665.85"]
    for name, changes in packs.items():
        hed, dat = data / f"{name}.hed", data / f"{name}.dat"
        entries = archives.unpack(hed.read_bytes(), dat.stat().st_size)
        with dat.open("rb") as src, (edit / f"data/{name}.dat").open("wb") as dst:
            (edit / f"data/{name}.hed").write_bytes(archives.pack(entries, src, dst, changes))
        sources += [f"data/{name}.dat", f"data/{name}.hed"]
    layout = relocated((stage / "layout.xml").read_text(encoding="utf-8"), sources)
    (stage / "layout_en.xml").write_text(layout, encoding="utf-8", newline="\n")
    image = stage / "new.iso"
    make_image(stage, "layout_en.xml", image)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.replace(output)
    (output.parent / "strings.tsv").write_text(
        "".join(f"{i}\t{va:X}\n" for i, va in where.items()), encoding="utf-8", newline="\n")
    print(f"{output}: {output.stat().st_size:,} bytes")


def english(entry):
    return fit.squeezed(entry) or None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--identity", action="store_true")
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args()
    if a.identity:
        build_identity(a.output or BUILD / "elvandia_identity.iso")
    elif a.marker:
        build(a.output or BUILD / "elvandia_marker.iso", marker.text)
    else:
        build(a.output or BUILD / "elvandia_en.iso", english)
