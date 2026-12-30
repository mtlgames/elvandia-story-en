"""Write the Japanese text into script/: python -X utf8 tools/extract.py (keeps the English already there).

script/elf.json     executable strings, id elf.<va>, box = text group, room = bytes available in place
script/rtb/*.json   dialogue and event text, id <script>.<literal number>, speaker = the Japanese nameplate
script/names.json   nameplates, translated once each and applied to every msg/evsprt literal that uses them
A line break inside a string is written as the two characters \\n."""
import json
from pathlib import Path

import archives
import check_rom
import disc
import elftext
import rtb

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
BOXES = {"msg": "msg", "easy_msg": "banner", "SetChapterTitle": "title", "SetClearCondition": "clear",
         "SetLoseCondition": "lose", None: "digit"}
CALLS = {0x29, 0x67, 0x68, 0x69, 0x6A}


def decode(raw):
    s = raw.decode("cp932")
    if "\\" in s:
        raise ValueError(f"backslash in {s!r}: the \\n escape would be ambiguous")
    return s.replace("\n", "\\n")


def encode(text):
    return text.replace("\\n", "\n").encode("cp932")


def sources():
    """(SLPM_665.85, {script name: .rtb bytes}) from the original disc."""
    with open(disc.DISC, "rb") as f:
        elf = disc.read(f, "SLPM_665.85")
        at = {p: (lba * 2048, size) for p, lba, size in disc.files(f)}
        hed = disc.read(f, "DATA/DMAP.HED")
        base, size = at["DATA/DMAP.DAT"]
        scripts = {}
        for e in archives.unpack(hed, size):
            if e.stamp and e.path.endswith(".rtb"):
                f.seek(base + e.offset)
                scripts[e.path.rsplit("/", 1)[1][:-4]] = f.read(e.size)
    return elf, scripts


def literals(data):
    """(number, bytes, consuming function, speaker bytes or None) of each non-ASCII literal."""
    symbols, ops = rtb.parse(data)
    number = -1
    for i, op in enumerate(ops):
        if op.code != rtb.STRING:
            continue
        number += 1
        raw = op.args[0]
        if raw.isascii():
            continue
        call = next((o for o in ops[i + 1:] if o.code in CALLS or o.block != op.block), None)
        name = None
        if call and call.block == op.block and call.code != rtb.CALLV:
            name = symbols.get(call.args[0])
        speaker = None
        if name == "msg":
            if ops[i + 2].code == rtb.STRING:  # first argument: the nameplate itself
                name = "nameplate"
            else:
                speaker = ops[i - 2].args[0]
        yield number, raw, name, speaker


def script_entries(scripts):
    """({script: [entries]}, [name entries]); print() is the developers' log and is left out."""
    files, names = {}, {}
    for stem, data in sorted(scripts.items()):
        entries = []
        for number, raw, call, speaker in literals(data):
            if call == "print":
                continue
            if call in ("nameplate", "evsprt", "uadsprt.nametag_set"):
                names.setdefault(raw, {"id": f"name.{len(names):03d}", "box": "name", "jp": decode(raw), "en": ""})
                continue
            entry = {"id": f"{stem}.{number}", "box": BOXES[call]}
            if speaker:
                entry["speaker"] = decode(speaker)
            entries.append({**entry, "jp": decode(raw), "en": ""})
        if entries:
            files[stem] = entries
    return files, list(names.values())


def elf_entries(elf):
    refs = elftext.xrefs(elf)
    entries, end, head = [], 0, None
    for group, va, raw, room in elftext.extract(elf):
        # a line nothing points at, packed right after another, is the next line of that block: batch them together
        if va in refs or va > end + 8:
            head = f"elf.{va:06x}"
        end = va + len(raw)
        entries.append({"id": f"elf.{va:06x}", "box": group, "room": room, "dup": head, "jp": decode(raw), "en": ""})
    return entries


def save(path, entries):
    """Write entries, carrying over the English of an earlier extraction."""
    if path.exists():
        old = {e["id"]: e for e in json.loads(path.read_text(encoding="utf-8"))}
        kept = {e["id"] for e in entries}
        if lost := [i for i, e in old.items() if e.get("en") and i not in kept]:
            raise ValueError(f"{path}: {lost[:5]} hold English but are no longer extracted")
        for e in entries:
            if prior := old.get(e["id"]):
                if prior.get("en") and prior["jp"] != e["jp"]:
                    raise ValueError(f"{path}: {e['id']} changed Japanese under its English")
                e["en"] = prior.get("en", "")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    check_rom.check()
    elf, scripts = sources()
    files, names = script_entries(scripts)
    for stem, entries in files.items():
        save(SCRIPT / "rtb" / f"{stem}.json", entries)
    save(SCRIPT / "names.json", names)
    strings = elf_entries(elf)
    save(SCRIPT / "elf.json", strings)
    print(f"{len(strings)} ELF strings, {sum(map(len, files.values()))} script lines in {len(files)} files, "
          f"{len(names)} names")


if __name__ == "__main__":
    main()
