"""The pre-commit check: every test file, four at a time, without the slow full-disc tests (marker `dvd`).
Only what failed is printed in full. Later phases add the text lint and the width gate to `steps`."""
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
    with ThreadPoolExecutor(4) as pool:
        sys.exit(int(any(list(pool.map(run, steps)))))
