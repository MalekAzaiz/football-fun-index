"""PostToolUse hook: format and lint a Python file right after Claude edits it.

Reads the hook payload (JSON) on stdin. Exit code 2 sends ruff's report back to Claude,
which then fixes the remaining problems itself.
"""

import json
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]


def main() -> int:
    payload = json.load(sys.stdin)
    file_path = payload.get("tool_input", {}).get("file_path", "")
    if not file_path.endswith(".py"):
        return 0

    def ruff(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["uv", "run", "--quiet", "ruff", *args, file_path],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
        )

    ruff("format")
    result = ruff("check", "--fix")
    if result.returncode != 0:
        print(f"ruff found problems in {file_path}:\n{result.stdout}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
