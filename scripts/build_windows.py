"""Build the downloadable Windows game: dist/Chenghu-Windows.zip.

Run with: uv run --with pyinstaller python scripts/build_windows.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "apps" / "game"
DIST = ROOT / "dist"


def main() -> None:
    PyInstaller.__main__.run(
        [
            str(GAME / "main.py"),
            "--name=Chenghu",
            "--noconfirm",
            "--clean",
            "--windowed",
            f"--paths={GAME}",
            f"--paths={ROOT}",
            f"--add-data={GAME / 'assets'};assets",
            # Loaded by name at run time, so the analysis cannot see them.
            "--hidden-import=glcontext",
            "--collect-submodules=glcontext",
            "--collect-all=DracoPy",
            "--collect-submodules=trimesh",
            f"--distpath={DIST}",
            f"--workpath={ROOT / 'build'}",
            f"--specpath={ROOT / 'build'}",
        ]
    )
    archive = shutil.make_archive(str(DIST / "Chenghu-Windows"), "zip", DIST, "Chenghu")
    print(f"{archive}: {Path(archive).stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
