"""The width gate's own rules, and script/ against them. The shots are checked by `tools/fit.py`, not here: work/ isn't in git."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import fit  # noqa: E402
import font  # noqa: E402
import marker  # noqa: E402


def entry(**kw):
    return {"id": "x.1", "box": "msg", "jp": "あ\\nい", "en": "", **kw}


def test_script_fits():
    assert list(fit.problems(fit.entries())) == []


def test_problems_are_reported():
    assert "no box" in next(fit.problems([entry(box="nowhere")]))
    assert "520" in next(fit.problems([entry(en="wide " * 40)]))
    assert "4 lines" in next(fit.problems([entry(en="a\\nb\\nc\\nd")]))
    assert list(fit.problems([entry(en="Short.\\nTwo.\\nThree.")])) == []


def test_variables_and_icons_count():
    assert fit.width("@ 0") == fit.ICON
    assert fit.width("%s") == fit.NAME
    assert fit.width("%3d") == fit.width("000") == 30
    assert fit.width("%s", "itemstat") == fit.RANK["itemstat"]


def test_markers_fill_but_keep_to_the_box():
    e = next(e for e in fit.entries() if e["id"] == "elf.4412a0")
    px = fit.limits(e)[0]
    assert px - 60 < fit.width(marker.text(e)) <= px


def test_wide_labels_are_squeezed_into_their_box():
    e = next(e for e in fit.entries() if e["id"] == "elf.440a38")
    px = fit.limits(e)[0]
    text = fit.squeezed({**e, "en": "Imperial Light Infantry"})
    assert text[1:] == "Imperial Light Infantry\x1f" and fit.width(text) <= px < fit.width(text[1:])
    assert fit.squeezed({**e, "en": "Ashley"}) == "Ashley"
    too_wide = {**e, "en": "Imperial Light Infantry " * 3}
    assert fit.squeezed(too_wide) == too_wide["en"] and "px" in next(fit.problems([too_wide]))


def test_every_printable_character_has_a_width():
    assert all(fit.advances()[code - 0x20] > 0 for code in font.CHARS)
