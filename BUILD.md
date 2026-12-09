# Build guide — MBCT Core

## Prerequisites

Use a clean Python 3.10–3.12 environment and install `requirements.txt`. Install PyInstaller with `requirements-build.txt`. Build on the same operating system and architecture as the intended deployment.

```bash
python -m pip install -r requirements-build.txt
pyinstaller MBCT_Core.spec --clean --noconfirm
```

The one-folder output is written to `dist/MBCT-Core/`. The spec includes declared static resources and reports optional folders that are absent. It does not fabricate atlases, templates, corpora, icons, or analysis results.

## External-resource deployment

Read `RESOURCES.md`. Supply large third-party resources beside the executable, in the documented per-user resource location, or through application settings. Do not place private user maps or ordinary output caches in the installer.

## Required packaged smoke test

1. Launch from a clean user account/machine without the source checkout on `PYTHONPATH`.
2. Open and close every workspace in light and dark themes.
3. Load a known NIfTI fixture and inspect coordinates, affines, thresholds, and exports.
4. Verify the intended external-resource available and unavailable states.
5. Complete a small end-to-end analysis appropriate to this project.
6. Confirm logs and outputs go to writable user-selected locations.
7. Test close behavior during background work.

Record the OS, Python/dependency versions, executable checksum, test fixture, result, and tester. A spec file and source tests do not demonstrate that these steps passed.
