"""Run the review agent of docs/decisions.md D10 over pairs files or story chapters, four at a time.

    python -X utf8 tools/review.py batch b001 b002 ...     work/review/<name>.txt -> work/review/<name>.md
    python -X utf8 tools/review.py story CHAPTER ...       work/qa/story/chapters/<name>.txt -> work/qa/story/reports/<name>.md

A report that already exists and is newer than its input is kept. Exit 1 if a review gave no report.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parents[1]
AGENT = "claude:claude-sonnet-5-6"
KINDS = {"batch": ("work/review", "work/review", "docs/reviewer-brief.md"),
         "story": ("work/qa/story/chapters", "work/qa/story/reports", "docs/story-reviewer-brief.md")}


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
    with ThreadPoolExecutor(4) as pool:
        failed = 0
        for line in pool.map(lambda n: review(kind, n), names):
            print(line, flush=True)
            failed |= "FAILED" in line
    return failed


if __name__ == "__main__":
    sys.exit(main())
