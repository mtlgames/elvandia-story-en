"""Press keys from a scene's savestate, one shot after each press, as a contact sheet.

    python -X utf8 tools/debug/tour.py ch1_battle_map "circle circle down circle" --out work/qa/m2/attack [--jp] [--wait 45]
A key can carry its own wait (circle:200) or hold time (down*30); `-:60` only waits. --jp uses the original disc's states.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("scene")
p.add_argument("keys")
p.add_argument("--out", required=True)
p.add_argument("--jp", action="store_true")
p.add_argument("--rom", default="build/elvandia_marker.iso")
p.add_argument("--states", default="work/states_marker")
p.add_argument("--wait", type=int, default=45)
p.add_argument("--save", help="keep the end of the tour as a new scene state of this name")
a, extra = p.parse_known_args()  # anything else goes to emu.py (--memcard, --script, --var)

rom, states = ("rom/Elvandia Story (Japan).iso", "work/states") if a.jp else (a.rom, a.states)
route, shots, frame = ["30 -"], [30], 30
for key in a.keys.split():
    key, _, wait = key.partition(":")
    key, _, hold = key.partition("*")
    hold, wait = int(hold or 6), int(wait or a.wait)
    route.append(f"{hold + wait} -" if key == "-" else f"{hold} {key};{wait} -")
    frame += hold + wait
    shots.append(frame - 1)
sys.exit(subprocess.run([
    sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), rom, "--state-in", f"{states}/{a.scene}.p2s",
    "--route-str", ";".join(route), "--frames", str(frame + 1), "--shots", ",".join(map(str, shots)),
    "--out", a.out, "--sheet", *extra, *(["--state-out", f"{states}/{a.save}.p2s"] if a.save else [])], cwd=ROOT).returncode)
