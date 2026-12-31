"""The parts of tools/batches.py fitted to this game: typography, wrapping, order and the per-line checks."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402


def entry(**kw):
    return {"id": "x.1", "box": "msg", "jp": "あ", "en": "", **kw}


def test_typeset():
    assert batches.typeset('"No," he said -- "it\'s..."') == "“No,” he said — “it’s…”"
    assert batches.typeset('Line\\n"Quote"') == "Line\\n“Quote”"


def test_dialogue_is_wrapped_to_the_box():
    long = "The enemy seems to be mostly heavy infantry with high defense, so let us attack with Master Weitz in the lead."
    shaped = batches.shape(entry(), long)
    assert shaped.count("\\n") == 1 and shaped.replace("\\n", " ") == long
    assert batches.shape(entry(), shaped) == shaped
    assert batches.problems(entry(), shaped, []) == []


def test_line_problems():
    assert batches.problems(entry(), batches.shape(entry(), "word " * 60 + "end"), [])
    assert any("printf" in p for p in batches.problems(entry(jp="%sと%d"), "%d and %s", []))
    assert any("control codes" in p for p in batches.problems(entry(jp="@ 0：決定"), "Confirm", []))
    assert any("unencodable" in p for p in batches.problems(entry(), "~", []))
    names = [(["シャルル"], ["Charles"], [])]
    assert any("honorific" in p for p in batches.problems(entry(jp="シャルル様！"), "Charles!", names))
    assert batches.problems(entry(jp="シャルル様！"), "Charles-sama!", names) == []


def test_story_order():
    names = ["fk0200", "WS0007", "elf", "fk0100", "WK0002", "fy1710", "WY0018", "fz0100"]
    assert sorted(names, key=lambda n: batches.story_order(Path(n))) == [
        "elf", "fk0100", "WK0002", "fk0200", "WS0007", "fy1710", "WY0018", "fz0100"]
