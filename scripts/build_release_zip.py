#!/usr/bin/env python3
"""Build release ZIP locally without storing binary artifacts in git."""

from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'nimbify-release.zip'
EXCLUDE_DIRS = {'.git', '__pycache__', '.venv', 'node_modules'}
EXCLUDE_FILES = {'nimbify-release.zip'}


def should_skip(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return True
    if rel.name in EXCLUDE_FILES:
        return True
    return False


def main() -> None:
    with zipfile.ZipFile(OUTPUT, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in ROOT.rglob('*'):
            if should_skip(path):
                continue
            if path.is_file():
                archive.write(path, path.relative_to(ROOT).as_posix())

    print(f'Created: {OUTPUT}')
    print(f'Size: {OUTPUT.stat().st_size} bytes')


if __name__ == '__main__':
    main()
