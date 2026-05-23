#!/usr/bin/env python3
"""Download and extract the default Vosk model into the portable data folder."""

from __future__ import annotations

import argparse
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from wacap.config import MODELS_DIR, AppConfig, DEFAULT_MODEL_NAME, DEFAULT_MODEL_URL  # noqa: E402


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} …")
    urllib.request.urlretrieve(url, dest)  # noqa: S310
    print(f"Saved {dest}")


def extract(zip_path: Path, target_dir: Path) -> Path:
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target_dir)
    # Zip contains single top-level folder matching model name.
    folders = [p for p in target_dir.iterdir() if p.is_dir()]
    if len(folders) == 1:
        return folders[0]
    return target_dir


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_MODEL_URL)
    parser.add_argument("--name", default=DEFAULT_MODEL_NAME)
    args = parser.parse_args()

    cfg = AppConfig.load()
    out = MODELS_DIR / args.name
    if out.exists():
        print(f"Model already present: {out}")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        zip_file = tmp_path / "model.zip"
        download(args.url, zip_file)
        extract(zip_file, MODELS_DIR)
    if not out.exists():
        print(f"Expected model folder missing: {out}", file=sys.stderr)
        return 1
    print(f"Ready: {out}")
    cfg.model_name = args.name
    cfg.save()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
