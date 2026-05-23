#!/usr/bin/env python3
"""Build WaCap as a single WaCap.exe plus portable data/ folder."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "WaCap.spec"
DATA_DIR = ROOT / "data"
DIST_ROOT = ROOT / "dist"
DIST_EXE = DIST_ROOT / "WaCap.exe"
DIST_DATA = DIST_ROOT / "data"
WORK_DIR = ROOT / "build" / "pyinstaller"


def _run(cmd: list[str]) -> None:
    print(" ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def _copy_data_dir() -> None:
    """Copy project data/ next to WaCap.exe (config, models, db)."""
    if not DATA_DIR.exists():
        DIST_DATA.mkdir(parents=True, exist_ok=True)
        print(f"No {DATA_DIR} yet — created empty {DIST_DATA}")
        print("Add models under dist\\data\\models\\ before first run.")
        return
    if DIST_DATA.exists():
        shutil.rmtree(DIST_DATA)
    shutil.copytree(DATA_DIR, DIST_DATA)
    print(f"Copied portable data to {DIST_DATA}")


def _clean_old_builds() -> None:
    for path in [DIST_ROOT, WORK_DIR]:
        if path.exists():
            shutil.rmtree(path)


def main() -> int:
    if not SPEC_PATH.exists():
        raise FileNotFoundError(f"Missing spec file: {SPEC_PATH}")

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("Installing PyInstaller…")
        _run([sys.executable, "-m", "pip", "install", "pyinstaller>=6.0"])

    _clean_old_builds()
    _run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--distpath",
            str(DIST_ROOT),
            "--workpath",
            str(WORK_DIR),
            str(SPEC_PATH),
        ]
    )

    if not DIST_EXE.exists():
        raise FileNotFoundError(f"Build failed: {DIST_EXE} not found")

    _copy_data_dir()

    print("\nBuild succeeded.")
    print(f"  Run:  {DIST_EXE}")
    print(f"  Data: {DIST_DATA}")
    print("\nShip both WaCap.exe and the data\\ folder together.")
    print("First run creates config.json in data\\ if missing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
