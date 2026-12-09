# Changelog

All notable changes are documented here.

## 1.2.1 — 2026-12-09

### Fixed

- Results now discovers MNI templates in the documented per-user MBCT resource directory as well as project and packaged locations.
- Source tests read UTF-8 source files explicitly on Windows, avoiding the platform's default legacy codec.
- Home-screen animation timers now have safe parent ownership, preventing delayed callbacks after a quickly closed window has deleted its labels.
- Added regression coverage for per-user MNI-template discovery and delayed animation shutdown, and synchronized the shared UI 1.1.0 manifest.

### Validation boundary

- The new checks are source-level tests with synthetic fixtures; they do not constitute a new empirical analysis, external-resource download, or packaged-executable validation.
- No public GitHub repository was modified during local preparation.

## 1.2.0 — 2026-12-09

### Changed

- Extracted a dedicated Core desktop shell with Home, Analysis, Results, and Help.
- Removed the edition switch and all dependencies on the retired full desktop entry point.
- Preserved the nct_application analysis package, CLI behavior, precomputed bundles, and numerical regression tests.
- Applied the shared blue-and-white light theme while retaining dark mode.
- Separated static resources from generated outputs, caches, and logs.

### Validation boundary

- Source tests use synthetic fixtures and offscreen Qt where applicable.
- No public GitHub repository was modified during local preparation.
- Target-platform executable builds, external-resource downloads, and live empirical analyses require separate release checks.
