import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ("specialists", "appointments", "notifications")
COMMON_PATH = str(ROOT / "packages" / "common")


@pytest.mark.parametrize("service", SERVICES)
def test_service_suite(service):
    cwd = ROOT / "services" / service
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{COMMON_PATH}{os.pathsep}{existing}" if existing else COMMON_PATH
    )
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-q"],
        cwd=cwd,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        pytest.fail(
            f"{service} suite failed\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
