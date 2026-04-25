#!/usr/bin/env python
"""Run formatter tests."""
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/test_formatter.py", "-v", "--tb=short"],
    cwd="/mnt/user-data/workspace/git-streak",
)
sys.exit(result.returncode)
