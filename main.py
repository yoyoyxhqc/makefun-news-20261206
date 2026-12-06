#!/usr/bin/env python3
"""Competition entry point: copies frontpage.png to /output/entry.png."""

from __future__ import annotations

import os
from pathlib import Path

SOURCE_PATH = Path(__file__).resolve().parent / "frontpage.png"
OUTPUT_DIR = Path("/output")
OUTPUT_PATH = OUTPUT_DIR / "entry.png"


def copy_entry(src: Path = SOURCE_PATH, dst: Path = OUTPUT_PATH) -> Path:
    """Copy src to dst byte-for-byte with mode 0644, creating parent dirs if needed."""
    if not src.is_file():
        raise FileNotFoundError(f"Source image not found: {src}")

    dst.parent.mkdir(parents=True, exist_ok=True)
    data = src.read_bytes()

    tmp_path = dst.with_name(f".{dst.name}.tmp.{os.getpid()}")
    try:
        tmp_path.write_bytes(data)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, dst)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise

    os.chmod(dst, 0o644)
    return dst


def main() -> None:
    copy_entry()


if __name__ == "__main__":
    main()
