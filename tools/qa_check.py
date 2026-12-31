"""Phase 8 QA gate: visual-QA verdicts + polish + ELF text coverage must all pass.

    python -X utf8 tools/qa_check.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]

STEPS = [
    ("qa_gate", [*PY, "tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"]),
    ("textcover", [*PY, "tools/skill.py", "textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"]),
]


def main():
    rc = 0
    for name, cmd in STEPS:
        print(f"== {name}", flush=True)
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            rc = r.returncode
    return rc


if __name__ == "__main__":
    sys.exit(main())
