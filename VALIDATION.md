# Validation — MBCT Core 1.2.1

Validation date: 2026-12-09 (UTC)

## Release status

MBCT Core 1.2.1 is a source-release candidate with regression, compilation, metadata, shared-infrastructure, CLI-smoke, and synthetic visual-QA checks. This is not a claim that a platform executable, external reference resource, or new empirical analysis has been validated.

Across the professional three-project workspace, **66/66 tests pass** in the pinned compatibility environment: Core **18/18**, Unified Neuroimaging Synthesis **29/29**, and MBCT Brain Viewer **19/19**. The same suites are rerun from the exact extracted delivery archives with inherited `PYTHONPATH` removed.

## Test commands

Run from the repository root:

```bash
# Linux offscreen Qt; use an equivalent desktop Qt setup on a workstation
QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 \
  python -X utf8 -m unittest discover -v -s . -p "test*.py"

python mbct_cli.py --version
python -m compileall -q .
```

On Windows PowerShell, use `python -X utf8 -m unittest discover -s . -p "test*.py"`. Source files are also read with explicit UTF-8 encoding where required.

## Observed checks

| Check | Result |
|---|---|
| Core unit/integration tests | 18/18 passed |
| Three-project tests | 66/66 passed |
| Isolated extracted-archive tests | 18/18 passed; exit code 0 |
| CLI version smoke test | `MBCT CLI 1.2.1` |
| Python/spec compilation | 57 files compiled successfully |
| `CITATION.cff` YAML parsing | Passed |
| Shared UI 1.1.0 manifest and file-hash verification | Passed |
| Project-specific About repository display/target | Passed |

The isolated run uses a separate extraction directory and the pinned environment without inherited `PYTHONPATH`. This checks that the delivery archive is self-contained and does not import modules from the original combined workspace.

## Pinned compatibility environment

| Package | Version |
|---|---:|
| Python | 3.12.12 |
| NumPy | 1.26.4 |
| SciPy | 1.11.4 |
| pandas | 2.2.3 |
| matplotlib | 3.8.4 |
| nibabel | 5.3.2 |
| nilearn | 0.10.4 |
| PyQt6 | 6.12.1 |
| Qt | 6.12.0 |
| PyYAML | 6.0.4 |

This environment checks the declared NumPy `<2` and nibabel `<5.5` compatibility range. It is not a full external-resource or optional-dependency validation. Runtime requirements constrain nibabel to `<5.5` because nibabel 5.5 requires NumPy 2.

## Regression scope

The 18 tests use synthetic fixtures, test doubles, temporary directories, and bundled numerical metadata. They cover:

- Core-only desktop boundaries, removal of the retired monolithic entry point, live light/dark theme changes, and safe delayed-animation shutdown.
- MNI-template discovery in the documented per-user resource directory, in addition to packaged/project locations.
- Bundled decoding/annotation metadata consistency and expected nominal-count metadata.
- Benjamini–Hochberg correction over the declared family, including missing values and monotonicity.
- Per-profile direct-annotation FDR correction.
- Surrogate two-sided plus-one p-value behavior and content-keyed surrogate-cache reuse.
- CBIG result parsing without imputing unavailable inference from overlap.
- Results-table p-value cleaning and missing-p behavior.
- A toy structured CLI export and its declared analysis/provenance fields.
- Shared-file integrity and repository-independent application structure.

Passing these tests does not turn toy or synthetic fixtures into empirical validation.

## Visual quality assurance

The three-project QA set contains **24 populated 1280×800 synthetic screens**, all rendered and inspected. Core contributes four: Home and Analysis in both blue-and-white light and dark navy themes. Synthesis and Viewer each contribute ten, including their new Connectivity and manual screens. Inspection covered readable controls/text, table/form contrast, navigation, black brain-canvas labels where applicable, and practical window sizing. These screens are QA fixtures, not scientific results.

## Explicitly not validated here

- No new full empirical MBCT analysis or live external CBIG atlas/reference run.
- No successful atlas, surface, or other external-resource download.
- No target-platform PyInstaller executable build or packaged-application smoke test.
- No new native Windows or macOS GUI/executable validation by this release check.
- No clinical, causal, or patient-specific inference validation.

Before a binary release, build on each target OS, install the declared runtime and external dependencies, supply licensed reference resources, run the packaged smoke tests in `BUILD.md` and `RELEASE.md`, and conduct scientific validation on appropriately characterized empirical data.
