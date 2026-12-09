# Core reference resources

## Shipped static resources

- `data/neurosynth_decoding.json`
- `data/neurotransmitter_mapping.json`
- `data/transcriptomics_mapping.json`
- `data/transcriptomics_mapping_mirror.json`
- `assets/graphical_abstract.png` and small theme logos
- `Exemplar1.nii.gz` as the existing example input

These are read-only source resources. Their numerical content must not be regenerated silently during an ordinary documentation or UI update.

## External resources

| Resource | Purpose | Expected source-tree folder |
|---|---|---|
| CBIG correspondence data | Live network correspondence and spin inference | `cbig_network_correspondence_data/` |
| MNI152 templates | Brain display | `mni_templates/` |
| JHU-ICBM white-matter atlases | White-matter labels | `white_matter_atlases/` |
| Neurosynth v7 corpus | Rebuilding decoding data, not reading the supplied JSON | `neurosynth_cache/corpus/` |
| neuromaps/AHBA caches | Direct annotation or bundle regeneration | Writable cache folders selected by the CLI |

Resource folders may instead be resolved from packaged resource paths or the per-user data directory. In particular, Results checks `<per-user directory>/mni_templates/` for display underlays. On Windows this is normally `%APPDATA%\MBCT\mni_templates`. Print the base directory with:

```bash
python -c "from paths import user_data_dir; print(user_data_dir())"
```

## Audit and acquisition

```bash
python fetch_reference_data.py
python fetch_reference_data.py --fetch
python fetch_reference_data.py --fetch --ahba   # large AHBA download
```

Third-party licences and data-use terms remain applicable. Some resources require manual acceptance and cannot be fetched automatically. Network failures, authentication problems, and partial downloads are errors to resolve, not zero-study or zero-association findings.

## Generated content

Do not commit surrogate caches, downloaded corpora, generated result tables, NIfTI results, startup logs, or user configuration. A precomputed bundle update is a substantive numerical release: record its generator, inputs, settings, validation, checksum, and release note.
