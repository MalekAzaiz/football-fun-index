"""Checks on the project scaffold itself: layer folders and the lint hook."""

import json
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
HOOK = PROJECT_DIR / ".claude" / "hooks" / "lint_python.py"


def test_layer_folders_exist() -> None:
    for layer in ["ingestion", "transform", "ml", "serving", "streaming", "orchestration"]:
        assert (PROJECT_DIR / layer).is_dir(), f"missing layer folder: {layer}"


def test_lint_hook_ignores_non_python_files() -> None:
    payload = json.dumps({"tool_input": {"file_path": "docs/ROADMAP.md"}})
    result = subprocess.run(
        [sys.executable, str(HOOK)], input=payload, capture_output=True, text=True
    )
    assert result.returncode == 0
