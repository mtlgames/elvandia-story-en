"""Run the review agent of docs/decisions.md D10 over pairs files or story chapters, four at a time.

    python -X utf8 tools/review.py batch b001 b002 ...     work/review/<name>.txt -> work/review/<name>.md
    python -X utf8 tools/review.py story CHAPTER ...       work/qa/story/chapters/<name>.txt -> work/qa/story/reports/<name>.md

    python -X utf8 tools/review.py gfx [telop movies credits]     gfx/ (outside `batches.py pairs`) -> work/review/gfx_<name>.md

A report that already exists and is newer than its input is kept. Exit 1 if a review gave no report.
"""
import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parents[1]
AGENT = "claude:claude-sonnet-5-6"
KINDS = {"batch": ("work/review", "work/review", "docs/reviewer-brief.md"),
         "story": ("work/qa/story/chapters", "work/qa/story/reports", "docs/story-reviewer-brief.md")}
GFX = {"telop": ("telop/*.tsv", "Narration cards, shown between chapters in story order (the first two digits are the route)."),
       "movies": ("movies.tsv", "Movie subtitles: movie, start, end (seconds), speaker. Over 20 characters a second is too fast."),
       "credits": ("credits.tsv", "Staff roll: start, end, kind. Check the reading of every name you know from other credits.")}


def gfx_pairs(name):
    """Write the pairs file of one set of gfx/ when its text changed."""
    files, about = GFX[name]
    out = [f"## {about}"]
    count = 0
    for path in sorted((ROOT / "gfx").glob(files)):
        with open(path, encoding="utf-8", newline="") as f:
            for *head, jp, en in list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))[1:]:
                out.append(f">> {' '.join(head)} | {jp}\n   {en}")
                count += 1
    text = "\n".join([*out, f"## END - {count} entries", ""])
    given = ROOT / f"work/review/gfx_{name}.txt"
    if not given.exists() or given.read_text(encoding="utf-8") != text:
        given.write_text(text, encoding="utf-8", newline="\n")
    return f"gfx_{name}"


def review(kind, name):
    source, reports, brief = KINDS[kind]
    given, out = ROOT / source / f"{name}.txt", ROOT / reports / f"{name}.md"
    if out.exists() and out.stat().st_size and out.stat().st_mtime > given.stat().st_mtime:
        return f"{name}: kept"
    out.parent.mkdir(parents=True, exist_ok=True)
    prompt = (f"{(ROOT / brief).read_text(encoding='utf-8')}\n\n## Dispatch\nRepo: {ROOT.as_posix()}\n"
              f"File to review: {given.as_posix()}\nRead it to its last line, then return the report.\n")
    run = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "review_agent.py", AGENT, "--out", str(out)],
                         input=prompt, encoding="utf-8", capture_output=True, cwd=ROOT)
    return f"{name}: " + ("done" if run.returncode == 0 else f"FAILED {run.stderr[-300:]}")


def main():
    kind, *names = sys.argv[1:]
    if kind == "gfx":
        kind, names = "batch", [gfx_pairs(n) for n in names or GFX]
    with ThreadPoolExecutor(4) as pool:
        failed = 0
        for line in pool.map(lambda n: review(kind, n), names):
            print(line, flush=True)
            failed |= "FAILED" in line
    return failed


if __name__ == "__main__":
    sys.exit(main())
