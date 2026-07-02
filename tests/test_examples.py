"""Smoke tests: each example script runs end-to-end (in a fresh process)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_EXAMPLES = _ROOT / "examples"
_SRC = _ROOT / "src"


@pytest.mark.parametrize(
    "script", ["runtime_example.py", "usage_example.py", "plugin_system_example.py"]
)
def test_example_runs(script: str) -> None:
    env = {"PYTHONPATH": str(_SRC)}
    result = subprocess.run(
        [sys.executable, str(_EXAMPLES / script)],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "[ok]" in result.stdout
