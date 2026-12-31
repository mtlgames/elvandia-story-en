"""Phase 4: every extracted string encodes back to the original bytes, and nothing Japanese is left out."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import elftext  # noqa: E402
import extract  # noqa: E402
import rtb  # noqa: E402

KANA = re.compile("[ぁ-ヺ]")


@pytest.fixture(scope="module")
def sources():
    return extract.sources()


def load(path):
    return json.loads((extract.SCRIPT / path).read_text(encoding="utf-8"))


def inside(va, ranges):
    return any(r[-2] <= va < r[-1] for r in ranges)


def test_script_files_match_the_disc(sources):
    """The committed script/ is what the extractor reads today, apart from the English."""
    elf, scripts = sources
    files, names = extract.script_entries(scripts)
    expected = {f"rtb/{stem}.json": entries for stem, entries in files.items()}
    expected.update({"names.json": names, "elf.json": extract.elf_entries(elf)})
    assert {p.relative_to(extract.SCRIPT).as_posix() for p in extract.SCRIPT.rglob("*.json")} == set(expected)
    for path, entries in expected.items():
        assert [{**e, "en": ""} for e in load(path)] == entries, path


def test_elf_roundtrip(sources):
    elf, _ = sources
    for e in load("elf.json"):
        va = int(e["id"][4:], 16)
        raw = extract.encode(e["jp"])
        assert elf[va - elftext.BASE:va - elftext.BASE + len(raw) + 1] == raw + b"\0", e["id"]
        assert len(raw) < e["room"], e["id"]


def test_xrefs_ignore_arithmetic_on_a_finished_address(sources):
    # 0x001797F0 adds a table's size to its address; read as a lui pair it hit an item description, and moving that
    # string broke the world map
    assert 0x001797F0 not in elftext.xrefs(sources[0])[0x00441700]


def test_rtb_roundtrip(sources):
    _, scripts = sources
    assert len(scripts) == 167
    names = {extract.encode(e["jp"]) for e in load("names.json")}
    for stem, data in scripts.items():
        old = [op.args[0] for op in rtb.strings(rtb.parse(data)[1])]
        assert rtb.rebuild(data, dict(enumerate(old))) == data, stem
        path = extract.SCRIPT / "rtb" / f"{stem}.json"
        for e in load(f"rtb/{stem}.json") if path.exists() else []:
            assert extract.encode(e["jp"]) == old[int(e["id"].rsplit(".", 1)[1])], e["id"]
            if "speaker" in e:
                assert extract.encode(e["speaker"]) in names, e["id"]


def test_rtb_resize():
    """A longer literal moves the rest of the file and nothing else."""
    _, scripts = extract.sources()
    data = scripts["fk0100"]
    old = [op.args[0] for op in rtb.strings(rtb.parse(data)[1])]
    new = rtb.rebuild(data, {3: b"x" * 255})
    assert [op.args[0] for op in rtb.strings(rtb.parse(new)[1])] == old[:3] + [b"x" * 255] + old[4:]
    assert len(new) == len(data) + 255 - len(old[3])
    with pytest.raises(ValueError, match="255"):
        rtb.rebuild(data, {3: b"x" * 256})


def test_rtb_coverage(sources):
    """Every non-ASCII literal is a line, a nameplate or the developers' print log."""
    _, scripts = sources
    names = {extract.encode(e["jp"]) for e in load("names.json")}
    total = 0
    for stem, data in scripts.items():
        path = extract.SCRIPT / "rtb" / f"{stem}.json"
        lines = {int(e["id"].rsplit(".", 1)[1]) for e in (load(f"rtb/{stem}.json") if path.exists() else [])}
        calls = {number: call for number, _, call, _ in extract.literals(data)}
        for number, op in enumerate(rtb.strings(rtb.parse(data)[1])):
            raw = op.args[0]
            if not raw.isascii():
                total += 1
                assert number in lines or raw in names or calls[number] == "print", f"{stem}.{number}"
    assert total == 10284


def test_elf_coverage(sources):
    """Every string holding kana, and every string a pointer or instruction aims at, is extracted or developer-only."""
    elf, _ = sources
    have = {int(e["id"][4:], 16) for e in load("elf.json")}
    ends = [(va, elf.index(b"\0", va - elftext.BASE) + elftext.BASE) for va in have]
    skip = elftext.DEBUG + elftext.NOT_TEXT
    missed = []
    at = elftext.DATA[0] - elftext.BASE
    while at < elftext.DATA[1] - elftext.BASE:
        end = elf.index(b"\0", at)
        text, va = elftext.decode(elf[at:end]), at + elftext.BASE
        # one kana alone is how binary data reads; a real one-character string is caught by its pointer below
        if text and len(KANA.findall(text)) > 1 and not inside(va, skip) and not any(a <= va < b for a, b in ends):
            missed.append((hex(va), text))
        at = end + 1
    for va in elftext.xrefs(elf):
        raw = elf[va - elftext.BASE:elf.index(b"\0", va - elftext.BASE)]
        # a string can sit right behind a float; then only wide characters tell it from binary data
        text = elftext.decode(raw)
        starts = not elf[va - elftext.BASE - 1] or (
            va % 4 == 0 and text and not any(c.isascii() for c in text) and not any(a <= va < b for a, b in ends))
        if (starts and text and not elftext.in_number(elf, va, raw)
                and va not in have and not inside(va, skip)):
            missed.append((hex(va), elftext.decode(raw)))
    assert not missed, f"{len(missed)}: {missed}"
