#!/usr/bin/env python3
"""Skill-local wrapper for validating a Nature-family optics manuscript pack."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def main() -> int:
    root = project_root()
    target = root / "codes" / "validate_manuscript_pack.py"
    result = subprocess.run([sys.executable, str(target), *sys.argv[1:]], cwd=root)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
