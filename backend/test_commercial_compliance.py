import subprocess
import sys
from pathlib import Path


def test_runtime_code_has_no_restricted_agent_framework():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "scripts/check_commercial_compliance.py", "--scope", "code"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
