"""Shared, versioned PyInstaller helpers for the three application repositories."""
from pathlib import Path
import os
import sys
from PyInstaller.utils.hooks import collect_all

EXCLUDE_PARTS = {'.git', '.github', '__pycache__', '.pytest_cache', '.idea', '.vscode'}
EXCLUDES = ['tkinter', 'PyQt5', 'PySide2', 'PySide6']


def add_dir(datas, root, name, dest=None):
    """Add an existing resource directory file-by-file; never invent resources."""
    source = Path(root)/name
    if not source.exists():
        print(f'[build] optional resource {name!r} not found; not bundled')
        return 0
    count = 0
    for path in source.rglob('*'):
        if not path.is_file() or any(part in EXCLUDE_PARTS for part in path.parts):
            continue
        relative = path.parent.relative_to(source)
        target = dest or name
        if str(relative) != '.': target = os.path.join(target, str(relative))
        datas.append((str(path), target)); count += 1
    print(f'[build] {name}: {count} file(s)')
    return count


def collect_packages(packages):
    datas, binaries, hiddenimports = [], [], []
    for package in packages:
        try:
            d, b, h = collect_all(package)
            datas += d; binaries += b; hiddenimports += h
            print(f'[build] collected {package}: {len(d)} data, {len(b)} binaries, {len(h)} imports')
        except Exception as exc:
            print(f'[build] collect_all({package}) skipped: {exc}')
    return datas, binaries, hiddenimports


def icon_for(root):
    assets = Path(root)/'assets'
    name = 'logo2_icon.ico' if sys.platform.startswith('win') else 'logo2_icon.icns'
    path = assets/name
    return str(path) if path.exists() and not sys.platform.startswith('linux') else None
