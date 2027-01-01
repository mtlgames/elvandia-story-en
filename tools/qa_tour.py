"""Phase 8 QA tour runner for Elvandia Story (SLPM-66585).

    python -X utf8 tools/qa_tour.py [--jp] [--jobs 3] [--only NAME ...] [--force]

Runs every menu, battle, dialogue, graphics, movie, and stress-save tour on build/elvandia_en.iso
(or --jp on the original disc into work/qa/tour_jp/ for EN|JP visual-QA pairing).
Uses $SKILL/scripts/pool.py for worker capping, timeouts, retries, and resume markers.
On English runs, attaches tools/lua/textcover.lua and mirrors logs into work/qa/cover/<name>/.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = str(Path(SCRIPTS) / "emu.py")
SHEET = str(Path(SCRIPTS) / "sheet.py")
EN_ISO = ROOT / "build/elvandia_en.iso"
JP_ISO = ROOT / "rom/Elvandia Story (Japan).iso"


def build_route(keys, default_wait=45):
    """Turn tour.py-style key string into (route_str, shots_list, total_frames)."""
    route, shots, frame = ["30 -"], [30], 30
    for key in keys.split():
        key, _, wait = key.partition(":")
        key, _, hold = key.partition("*")
        hold, wait = int(hold or 6), int(wait or default_wait)
        route.append(f"{hold + wait} -" if key == "-" else f"{hold} {key};{wait} -")
        frame += hold + wait
        shots.append(frame - 1)
    return ";".join(route), shots, frame + 1


# Stress-dialogue lines for strview (widest lines, 3-line boxes, special punctuation, widest nameplates, digits)
STRESS_DIALOGUE = [
    ("WH0011.98", "Ashley", "And so you took this road, hoping to escape to another country, eh?"),
    ("WY0024.124", "Emilia", "But if it were known that I was your mother, it would all have been\nfor nothing. So I put on a mask, and with it I sealed away my love…"),
    ("fh2700.65", "Stanley", "All right, everyone, leave the phantoms of the Four Heavenly\nKings alone! Find whoever’s using the magic and take them down!!"),
    ("stress_3line", "Hightower & Zeno", "Line one tests the full 520-pixel width with “smart quotes” and\nan em-dash — plus Renée’s accent and trailing ellipsis…\nLine three verifies bottom-margin clearance inside the box!"),
    ("stress_plate2", "Traveler’s Child", "Checking wide speaker nameplates and punctuation:\n“Single”, “double”, 0123456789, !?()[] — all clear?"),
    ("stress_plate3", "King of Genes", "Wait — you mean the Staff of Gialan, the Sword of Gwyn,\nand the Gray Glaesum are all resonating at once!?"),
]


# Tour definitions: every screen group, flow screen, redrawn graphic, movie, and stress save.
TOURS = [
    # --- Group 1: Title, Graphics & System Menus ---
    {"name": "sys_title", "kind": "state", "scene": "title",
     "keys": "-:60 start:60 down:40 down:40 down:40 up:40", "sheet": "full", "jp": True},
    {"name": "sys_options", "kind": "state", "scene": "wmap_options",
     "keys": "down:20 circle:40 right:30 cross:60 down:25 down:25 down:25 down:25", "sheet": "full", "jp": True},
    {"name": "sys_pos", "kind": "state", "scene": "wmap_options",
     "keys": "up:15 up:15 up:15 up:15 up:15 up:15 up:15 up:15 up:20 circle:80 circle:80", "sheet": "full", "jp": True},
    {"name": "sys_save_max", "kind": "state", "scene": "wmap_save", "sav": "work/saves/stress_max.ps2",
     "keys": "circle:200 circle:200 left:30 circle:200", "sheet": "full", "jp": True,
     "crops": [("slots_zoom", "60,80,520,140", 2)]},
    {"name": "sys_load_max", "kind": "state", "scene": "title_load", "sav": "work/saves/stress_max.ps2",
     "keys": "-:100 circle:200 down:45 circle:200", "sheet": "full", "jp": True},
    {"name": "sys_memcard_blank", "kind": "state", "scene": "wmap_save", "sav": "work/saves/blank_card.ps2",
     "keys": "-:60 left:30 circle:250 circle:250 left:30 circle:250", "sheet": "full", "jp": True},

    # --- Group 2: World Map, Status (incl. 53%-squeezed headers), Shop, Upgrade, Class Change, Lab, Dictionary ---
    {"name": "wmap_hub", "kind": "state", "scene": "worldmap_ch2",
     "keys": "-:60 circle:100 down:45 cross:60", "sheet": "full", "jp": True},
    {"name": "wmap_status", "kind": "state", "scene": "wmap_status",
     "keys": "r1:80 r1:80 r1:80 r1:80 r1:80 r1:80 square:60 circle:60", "sheet": "full", "jp": True,
     "crops": [("hdr_zoom", "0,75,640,56", 2)]},
    {"name": "wmap_shop_buy", "kind": "state", "scene": "wmap_shop_buy",
     "keys": "circle:80 up:45 circle:80 r1:60 r1:60 r1:60 circle:80 circle:100", "sheet": "full", "jp": True},
    {"name": "wmap_shop_sell", "kind": "state", "scene": "wmap_shop",
     "keys": "right:45 circle:100 circle:80 circle:80 cross:45", "sheet": "full", "jp": True},
    {"name": "wmap_upgrade", "kind": "state", "scene": "wmap_upgrade",
     "keys": "circle:80 circle:80 r1:60 r1:60 down:30 circle:80 cross:60 triangle:60", "sheet": "full", "jp": True},
    {"name": "wmap_class_change", "kind": "state", "scene": "wmap_upgrade",
     "scripts": ["tools/debug/poke.lua", "tools/debug/force_cc.lua"],
     "vars": ["POKE='370598=0A,3705D4=03,3705D5=2E,3705D6=01,3705D7=03,3705D8=01,3705D9=05'"],
     "keys": "-:60 -:120 -:200 circle:150 circle:75 circle:100 circle:150", "sheet": "full", "jp": True,
     "crops": [("popup_zoom", "120,160,400,160", 2)]},
    {"name": "wmap_lab", "kind": "state", "scene": "wmap_codex",
     "keys": "circle:80 circle:80 cross:60 cross:60 down:45 circle:80 down:20 circle:90 circle:90", "sheet": "full", "jp": True},
    {"name": "wmap_stories", "kind": "state", "scene": "wmap_codex",
     "keys": "down:30 down:30 circle:100 circle:120 circle:80 down:30 circle:100 down:30 circle:100", "sheet": "full", "jp": True},
    {"name": "wmap_stories_long", "kind": "state", "scene": "wmap_codex",
     "keys": "down:25 down:25 circle:90 down:20 down:20 down:20 circle:60 cross:40 down:20 down:20 circle:60 cross:40 down:20 circle:60 cross:40 down:20 circle:60 cross:40 down:20 circle:60 cross:40 down:20 circle:60 cross:40 down:20 down:20 down:20 down:20 down:20 down:20 circle:60",
     "sheet": "full", "jp": False},
    {"name": "wmap_dict", "kind": "state", "scene": "wmap_dictionary",
     "keys": "circle:60 cross:60 down:45 down:45 right:30 circle:80 down:45 circle:60", "sheet": "full", "jp": True},
    {"name": "wmap_dict_long", "kind": "state", "scene": "wmap_dictionary",
     "keys": "down:20 down:20 down:20 right:30 down:20 down:20 circle:70 cross:40 left:30 down:20 down:20 down:20 down:20 down:20 down:20 down:20 down:20 down:20 right:30 down:20 down:20 circle:70 cross:40 down:20 circle:70",
     "sheet": "full", "jp": False},

    # --- Group 3: Battle Prep, Goals, Procurement, Battle Map, Combat, Status Help, Event Banner ---
    {"name": "btl_prep", "kind": "state", "scene": "ch1_battle_prep",
     "keys": "down:15 circle:80 circle:60 cross:45 down:20 circle:80 cross:60 down:20 circle:90", "sheet": "full", "jp": True},
    {"name": "btl_goals", "kind": "state", "scene": "ch2_battle_prep",
     "keys": "-:30 down:15 down:15 down:20 circle:100 circle:100 circle:100", "sheet": "full", "jp": True},
    {"name": "btl_procurement", "kind": "state", "scene": "ch2_battle_prep",
     "scripts": ["tools/debug/put.lua"],
     "vars": ["WORD='46f708+4=0@40|46f708+0=1F4@40|470e60+7c=0@200|4711a8+14=2@200|4711a8+18=0@200|4711a8+0=64@200|470e60+0=258@200'"],
     "keys": "-:150 -:150 -:100 circle:60 circle:60", "sheet": "full", "jp": True,
     "crops": [("tabs_zoom", "0,60,640,80", 2)]},
    {"name": "btl_map_menu", "kind": "state", "scene": "ch1_battle_map",
     "keys": "cross:45 up:45 up:45 up:45 circle:60 down:45 circle:45 cross:45", "sheet": "full", "jp": True},
    {"name": "btl_combat", "kind": "state", "scene": "ch1_battle_map",
     "keys": "circle:45 circle:45 circle:45 circle:45 circle:45 cross:45", "sheet": "full", "jp": True},
    {"name": "btl_status_help", "kind": "state", "scene": "ch1_battle_status",
     "keys": "triangle:45 down:45 down:45 down:45 right:45 right:45 down:45 down:45", "sheet": "full", "jp": True},
    {"name": "btl_recruit_banner", "kind": "state", "scene": "ch11_recruit",
     "keys": "-:60 circle:150 circle:150 circle:55 -:40 circle:60", "sheet": "full", "jp": True,
     "crops": [("plate_zoom", "160,290,320,90", 3)]},

    # --- Group 4: Dialogue Boxes (zoomed 2x text-box crops) ---
    {"name": "dlg_ch1", "kind": "state", "scene": "ch1_dialogue",
     "keys": "-:150 circle:160 circle:160 circle:160 circle:160 circle:160", "sheet": "dialogue", "jp": True},
    {"name": "dlg_ch10_dark", "kind": "state", "scene": "ch10_dark_map",
     "keys": "-:150 circle:160 circle:160 circle:160 circle:160", "sheet": "dialogue", "jp": True},
    {"name": "dlg_ch10_shine", "kind": "state", "scene": "ch10_shine_map",
     "keys": "-:150 circle:160 circle:160 circle:160 circle:160", "sheet": "dialogue", "jp": True},
    {"name": "dlg_ch26_true", "kind": "state", "scene": "ch26_true_dlg",
     "keys": "-:150 circle:160 circle:160 circle:160 circle:160", "sheet": "dialogue", "jp": True},
    {"name": "dlg_stress", "kind": "strview", "sheet": "dialogue", "jp": False},

    # --- Group 5: Redrawn Graphics & Movies (cold-boot shots) ---
    {"name": "gfx_prologue", "kind": "state", "scene": "ch1_intro_telop",
     "keys": "-:100 -:200 -:200 -:200 -:200 -:200", "sheet": "movie", "jp": True},
    {"name": "gfx_ch1_card", "kind": "cold_warp", "scene": "ch1_intro_telop",
     "frames": 7000, "shots": [5000, 5300, 5700, 6500, 6700, 6900], "sheet": "movie", "jp": True},
    {"name": "mov_staffroll", "kind": "cold_warp", "scene": "ending_staffroll",
     "frames": 3600, "shots": [700, 1000, 1500, 2100, 2800, 3500], "sheet": "movie", "jp": True},
    {"name": "mov_m00", "kind": "cold_warp", "scene": "ending_staffroll", "vars": ["MOVIE='m00'"],
     "frames": 1500, "shots": [750, 900, 1080, 1230, 1410], "sheet": "sub", "jp": True},
    {"name": "mov_m01", "kind": "cold_warp", "scene": "ending_staffroll", "vars": ["MOVIE='m01'"],
     "frames": 1800, "shots": [650, 740, 880, 1050, 1300, 1550], "sheet": "sub", "jp": True},
    {"name": "mov_m04", "kind": "cold_warp", "scene": "ending_staffroll", "vars": ["MOVIE='m04'"],
     "frames": 1700, "shots": [900, 1080, 1260, 1440, 1620], "sheet": "sub", "jp": True},
    {"name": "mov_m07", "kind": "cold_warp", "scene": "ending_staffroll", "vars": ["MOVIE='m07'"],
     "frames": 1950, "shots": [840, 1080, 1210, 1360, 1580, 1800], "sheet": "sub", "jp": True},

    # --- Group 6: Stress Saves (cold boot with --sav, + zoomed crops of numbers/titles/items) ---
    {"name": "stress_max", "kind": "cold_sav", "sav": "work/saves/stress_max.ps2",
     "route_str": "780 -;8 start;90 -;8 circle;150 -;8 circle;240 -;8 circle;90 -;8 left;30 -;8 circle;450 -;8 circle;100 -;8 circle;100 -;8 cross;80 -;8 down;30 -;8 down;30 -;8 down;30 -;8 down;30 -;8 down;30 -;8 circle;100 -",
     "shots": [1180, 1300, 1940, 2140, 2550], "frames": 2600, "sheet": "full", "jp": False,
     "crops": [("fields_zoom", "0,50,640,220", 2)]},
    {"name": "stress_zero", "kind": "cold_sav", "sav": "work/saves/stress_zero.ps2",
     "route_str": "780 -;8 start;90 -;8 circle;150 -;8 circle;240 -;8 circle;90 -;8 left;30 -;8 circle;450 -;8 circle;100 -;8 circle;100 -",
     "shots": [1180, 1300, 1940, 2140], "frames": 2200, "sheet": "full", "jp": False},
    {"name": "stress_shine", "kind": "cold_sav", "sav": "work/saves/stress_shine.ps2",
     "route_str": "780 -;8 start;90 -;8 circle;150 -;8 circle;240 -;8 circle;90 -;8 left;30 -;8 circle;490 -",
     "shots": [1180, 1300, 1920], "frames": 1960, "sheet": "full", "jp": False},
    {"name": "stress_dark", "kind": "cold_sav", "sav": "work/saves/stress_dark.ps2",
     "route_str": "780 -;8 start;90 -;8 circle;150 -;8 circle;240 -;8 circle;90 -;8 left;30 -;8 circle;490 -",
     "shots": [1180, 1300, 1920], "frames": 1960, "sheet": "full", "jp": False},
]


def job_key(job, iso_path, is_jp):
    st = iso_path.stat()
    raw = json.dumps({"job": job, "jp": is_jp, "size": st.st_size, "mtime": int(st.st_mtime)}, sort_keys=True)
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def make_sheets(out_dir, job, is_strview=False):
    for old in out_dir.glob("sheet*.png"):
        old.unlink()
    if is_strview:
        srcs = sorted(str(p) for p in out_dir.glob("str_*.png"))
    else:
        srcs = sorted(str(p) for p in out_dir.glob("f[0-9]*.png"))
    if not srcs:
        return 1
    mode = job["sheet"]
    if mode == "dialogue":
        cmd = [*PY, SHEET, *srcs, "--crop", "0,320,640,160", "--zoom", "2", "--cols", "1", "--max", "6",
               "--changed", "0.002", "--out", str(out_dir / "sheet.png")]
    elif mode == "sub":
        cmd = [*PY, SHEET, *srcs, "--crop", "0,340,640,108", "--zoom", "2", "--cols", "1", "--max", "6",
               "--changed", "0.0", "--out", str(out_dir / "sheet.png")]
    elif mode == "movie":
        cmd = [*PY, SHEET, *srcs, "--div", "1", "--cols", "2", "--max", "6",
               "--changed", "0.0", "--out", str(out_dir / "sheet.png")]
    else:
        cmd = [*PY, SHEET, *srcs, "--div", "1", "--cols", "2", "--max", "6",
               "--changed", "0.005", "--out", str(out_dir / "sheet.png")]
    rc = subprocess.run(cmd, cwd=ROOT).returncode
    if rc:
        return rc
    for cname, crect, czoom in job.get("crops", []):
        cdir = out_dir.parent / f"{job['name']}_{cname}"
        cdir.mkdir(parents=True, exist_ok=True)
        for old in cdir.glob("sheet*.png"):
            old.unlink()
        rc = subprocess.run([*PY, SHEET, *srcs, "--crop", crect, "--zoom", str(czoom), "--cols", "1", "--max", "4",
                             "--changed", "0.005", "--out", str(cdir / "sheet.png")], cwd=ROOT).returncode
        if rc:
            return rc
    return 0


def run_job(job, is_jp):
    iso = JP_ISO if is_jp else EN_ISO
    states = ROOT / ("work/states" if is_jp else "work/states_en")
    base_out = ROOT / ("work/qa/tour_jp" if is_jp else "work/qa/tour")
    out_dir = base_out / job["name"]
    out_dir.mkdir(parents=True, exist_ok=True)
    run_log = out_dir / "run_stdout.log"

    # Clean old shots so sheets only reflect this run
    for old in list(out_dir.glob("f[0-9]*.png")) + list(out_dir.glob("str_*.png")):
        old.unlink()

    kind = job["kind"]
    if kind == "strview":
        import font  # noqa: E402
        tsv = out_dir / "stress_lines.tsv"
        with tsv.open("wb") as f:
            for sid, spk, body in STRESS_DIALOGUE:
                raw_spk = font.encode(spk)
                raw_body = font.encode(body).replace(b"\n", b"\\n")
                f.write(sid.encode("ascii") + b"\t" + raw_spk + b"\t" + raw_body + b"\n")
        cmd = [*PY, EMU, str(iso), "--out", str(out_dir),
               "--script", "tools/debug/strview.lua",
               "--script", "tools/lua/textcover.lua",
               "--var", f"STRFILE='{tsv.resolve().as_posix()}'",
               "--frames", "4000", "--timeout", "600", "--smoke"]
        rc = pool.run_cmd(cmd, run_log, timeout=660)
        if rc == 0:
            rc = make_sheets(out_dir, job, is_strview=True)
    else:
        cmd = [*PY, EMU, str(iso), "--out", str(out_dir), "--timeout", "600"]
        scripts = list(job.get("scripts", []))
        vars_ = list(job.get("vars", []))
        if not is_jp:
            scripts.append("tools/lua/textcover.lua")

        if kind == "state":
            state_file = states / f"{job['scene']}.p2s"
            if not state_file.exists():
                run_log.write_text(f"missing savestate: {state_file}\n", encoding="utf-8")
                return 2
            route_str, shots, frames = build_route(job["keys"])
            cmd += ["--state-in", str(state_file), "--route-str", route_str,
                    "--frames", str(frames), "--shots", ",".join(map(str, shots))]
        elif kind == "cold_warp":
            scripts.insert(0, "tools/debug/warp.lua")
            vars_.insert(0, f"SCENE='{job['scene']}'")
            cmd += ["--frames", str(job["frames"]), "--shots", ",".join(map(str, job["shots"])), "--smoke"]
        elif kind == "cold_sav":
            scripts.insert(0, "tools/debug/warp.lua")
            cmd += ["--route-str", job["route_str"], "--frames", str(job["frames"]),
                    "--shots", ",".join(map(str, job["shots"])), "--smoke"]
        else:
            raise ValueError(f"unknown kind: {kind}")

        if job.get("sav"):
            cmd += ["--sav", str(ROOT / job["sav"])]
        for sc in scripts:
            cmd += ["--script", sc]
        for v in vars_:
            cmd += ["--var", v]

        rc = pool.run_cmd(cmd, run_log, timeout=660)
        if rc == 0:
            rc = make_sheets(out_dir, job, is_strview=False)

    if rc == 0 and not is_jp:
        cov_dir = ROOT / "work/qa/cover" / job["name"]
        cov_dir.mkdir(parents=True, exist_ok=True)
        src_log = out_dir / "log.txt"
        if src_log.exists():
            shutil.copy2(src_log, cov_dir / "log.txt")
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jp", action="store_true", help="Run JP reference tour into work/qa/tour_jp/")
    ap.add_argument("--jobs", type=int, default=3, help="Parallel emulator workers (default 3)")
    ap.add_argument("--only", nargs="+", help="Run only named tours")
    ap.add_argument("--force", action="store_true", help="Ignore resume markers")
    a = ap.parse_args()

    iso = JP_ISO if a.jp else EN_ISO
    if not iso.exists():
        sys.exit(f"missing ISO: {iso}")

    if not a.jp:
        cov_root = ROOT / "work/qa/cover"
        cov_root.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "build/strings.tsv", cov_root / "strings.tsv")

    selected = [t for t in TOURS if (not a.jp or t.get("jp", True)) and (not a.only or t["name"] in a.only)]
    by_name = {t["name"]: t for t in selected}
    base_out = ROOT / ("work/qa/tour_jp" if a.jp else "work/qa/tour")

    res = pool.run_pool(
        [t["name"] for t in selected],
        lambda n: run_job(by_name[n], a.jp),
        workers=max(1, min(3, a.jobs)),
        key=None if a.force else (lambda n: job_key(by_name[n], iso, a.jp)),
        marker=None if a.force else (lambda n: base_out / n / "done"),
        retries=1,
        cost=lambda n: by_name[n].get("frames", 1200),
    )
    ok = sum(v in ("ok", "skipped") for v in res.values())
    bad = [(n, v) for n, v in res.items() if v not in ("ok", "skipped")]
    for n, v in res.items():
        print(f"  {n:22s} {v}")
    print(f"qa_tour ({'JP' if a.jp else 'EN'}): {ok}/{len(res)} ok, {len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
