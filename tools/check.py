"""The pre-commit check: every test file, four at a time, without the slow full-disc tests (marker `dvd`), the text lint,
the width gate and the movie captions. Only what failed is printed in full."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(step):
    name, args = step
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout + r.stderr).strip().splitlines() or ["(no output)"]
    print(f"{name}: " + ("\n".join(lines) + f"\nexit {r.returncode}" if r.returncode else lines[-1]), flush=True)
    return r.returncode


if __name__ == "__main__":
    tests = sorted(f.relative_to(ROOT).as_posix() for f in (ROOT / "tests").glob("test_*.py"))
    if not tests:
        sys.exit("no tests found in tests/")
    steps = [(t, ["-m", "pytest", "-q", "-m", "not dvd", t]) for t in tests]
    steps += [("lint", ["tools/batches.py", "lint"]), ("fit", ["tools/fit.py"]), ("movies", ["tools/movies.py"])]
    if "--disc" in sys.argv[1:]:
        steps += [("verify_disc", ["tools/verify_disc.py"]),
                  ("jp_left", ["tools/jp_check.py"]),
                  ("story_polish", ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv",
                                    "work/qa/story/verdicts", "--polish", "docs/polish.md"])]
    with ThreadPoolExecutor(4) as pool:
        sys.exit(int(any(list(pool.map(run, steps)))))
