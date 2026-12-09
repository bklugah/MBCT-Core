# MBCT Core

**Multimodal Brain Network Characterization — desktop application and command-line interface**

MBCT Core characterizes a volumetric brain map through quantitative network correspondence, meta-analytic functional decoding, PET receptor/transporter association, and AHBA transcriptomic association. It provides spatial-null inference where supported by the selected method, explicit Benjamini–Hochberg FDR fields, and structured, provenance-rich exports.

## Application boundary

This repository contains exactly two user entry points:

- `mbct_core.py` — Home, Analysis, Results, and Help desktop workflow.
- `mbct_cli.py` — non-interactive analysis and export.

The `nct_application/` package contains Core's analysis engine and supporting libraries. It is required. The retired full desktop application, standalone Brain Viewer, and Unified Neuroimaging Synthesis are not part of this repository.

## Scientific scope

- Network correspondence uses the configured CBIG implementation and reference atlases. Missing empirical inference remains unavailable; values are never imputed from overlap.
- PET and AHBA associations use the shipped precomputed numerical bundles or explicitly configured resources. Spatial-autocorrelation-preserving surrogates support the declared null procedures.
- FDR correction is computed within the family identified in each output. Nominal significance, FDR-adjusted significance, and inference availability are separate concepts.
- Cross-modal profile agreement is descriptive. Receptor density and homologous gene expression are not independent biological validation.
- Outputs support research, spatial annotation, and hypothesis generation—not causal claims or patient-specific molecular inference.

## Installation

Python 3.10–3.12 is recommended. Use a clean virtual environment:

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The CBIG package and its reference data have their own upstream terms and installation requirements. If dependency resolution changes NumPy or nibabel, recreate the environment and install the constraints again before analysis.

## Run

```bash
python mbct_core.py
python mbct_cli.py --help
python mbct_cli.py atlases --help
python mbct_cli.py analyze --help
```

The desktop launcher imports `mbct_core_app.py` directly. There is no edition switch and no dependency on the retired monolithic entry point.

## Reference resources

Static resources shipped here are limited to the graphical abstract, small application logos, and the precomputed JSON bundles under `data/`. Generated results, surrogate caches, user settings, downloaded corpora, and logs are not source resources.

Depending on the selected analysis, configure:

- `cbig_network_correspondence_data/` — CBIG atlas/reference distribution.
- `mni_templates/` — optional display templates.
- `white_matter_atlases/` — optional JHU labels.
- `neurosynth_cache/corpus/` — only when rebuilding precomputed decoding resources; not required merely to read the shipped JSON bundle.

Run the resource audit for guided checks:

```bash
python fetch_reference_data.py
```

The Results display searches packaged/project `mni_templates/` folders and the per-user `mni_templates/` directory reported by `paths.user_data_dir()` (on Windows, normally `%APPDATA%\MBCT\mni_templates`). Resource acquisition can require network access and substantial disk space. A missing resource must be resolved or reported; it is not an empty empirical result. See `RESOURCES.md` and `CLI.md`.

## Outputs and reproducibility

Exports distinguish correspondence, annotation, agreement, and provenance records. Depending on the workflow, they include input names and hashes, atlas/profile identifiers, thresholds, occupied-unit counts, surrogate settings, correction families, package versions, and warnings. Cache files are content-keyed and belong in writable user storage.

Do not upload generated result CSV/NIfTI files, surrogate caches, startup logs, user configuration, or downloaded reference datasets as ordinary source updates. Update a precomputed JSON bundle only when its inputs and numerical generation have intentionally been regenerated and independently checked.

## Themes and shared infrastructure

The light option is an accessible blue-and-white theme: white/near-white surfaces, dark navy text, blue active controls, and pale-blue selection states. The dark navy option is retained. Brain canvases remain black where required for visualization contrast.

`shared_manifest.json` pins the shared UI release and SHA-256 hash of every shared file. Shared files are maintained from one canonical workspace and synchronized; do not edit them independently in this repository.

## Validation

```bash
python -m unittest discover -v -s . -p "test*.py"
python -m compileall -q .
```

On Windows PowerShell, `python -X utf8 -m unittest discover -s . -p "test*.py"` is also supported; the source tests themselves declare UTF-8 explicitly where needed.

The tests use synthetic fixtures and bundled numerical metadata. They do not replace a full analysis against externally supplied CBIG atlases, a target-platform executable test, or scientific validation on a new dataset. See `VALIDATION.md` for the actual release-check scope.

## Build

```bash
python -m pip install -r requirements-build.txt
pyinstaller MBCT_Core.spec --clean --noconfirm
```

Build on each target operating system. A spec file is supplied, but a successful executable build is never assumed from source tests alone. See `BUILD.md` and `RELEASE.md`.

## Licence and citation

GPL-3.0; see `LICENSE`. Cite the software release actually used through `CITATION.cff`, along with the original methods and reference resources named in the application's Help/About content.
