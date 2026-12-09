# MBCT command-line interface

`mbct_cli.py` provides live NCT network correspondence, network-level annotation from the supplied numerical bundles, and optional direct map-/overlap-level PET/AHBA annotation. It supports batch processing and headless/HPC use.

MBCT is a framework for spatial annotation, comparison, and hypothesis generation. Its outputs are not causal decodings or patient-specific molecular measurements.

## Installation and resources

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Correspondence additionally requires `cbig_network_correspondence_data/`; annotation requires the supplied `data/` bundles. Direct annotation requires the developer/reference stack:

```bash
pip install -r requirements-precompute.txt
```

The first direct run may also download neuromaps and AHBA resources. Apply the offline CBIG patch described in `README.md` when needed.

## Correspondence and network-level annotation

```bash
python mbct_cli.py analyze --input map.nii.gz --atlas EG17 --out results/
python mbct_cli.py analyze --input "maps/*.nii.gz" --atlas TY17 --out results/
python mbct_cli.py analyze --input map.nii.gz --atlas EG17 --format json
```

Important options:

| Option | Default | Meaning |
|---|---|---|
| `--data-type` | `Metric` | `Metric`, `Hard`, or `Soft` |
| `--threshold` | `[0, Inf]` | Metric/Soft footprint range |
| `--alpha` | `0.05` | Threshold for nominal and FDR flags |
| `--top` | `10` | Formatted legacy display only; numerical exports retain all targets |
| `--no-annotations` | off | Correspondence only |
| `--out` | stdout | Structured output directory |

Every network is retained even when its p value is unavailable. Missing p values are never derived from overlap or replaced with constants.

NCT rotation count is controlled by the installed CBIG reference configuration; this wrapper does not set or infer that external setting. NCT p values are the empirical spin-test proportions returned by CBIG, without a BrainSMASH-style `+1` added by MBCT.

With `--out`, the CLI writes:

- `correspondence.csv`: overlap, NCT p, single-run BH q, nominal/FDR flags, and null/FDR metadata;
- `network_annotations.csv`: every available network–target numerical record;
- `mbct_results.csv`: backward-compatible correspondence rows with formatted annotations;
- `mbct_results.json`: complete structured results;
- `provenance.json`: arguments, input and bundle hashes, failures, and runtime settings.

Network-annotation BH correction uses a documented **single-run** family across available network–target tests within each input × atlas × modality. No broader grouped correction is applied; any such correction requires an explicit separate analysis.

## Direct map- and overlap-level annotation

```bash
python mbct_cli.py analyze --input map.nii.gz --atlas TY17 \
    --direct --out results/ --null-cache direct_cache/
```

By default, the anchoring network is the highest-Dice network with nominal NCT `p < alpha`. If none qualifies, map-level annotation still runs and the absence of overlap/network profiles is reported. Select an anchor explicitly with:

```bash
--direct-network TY17:DefaultB
```

Other options include `--direct-modules pet,genes`, `--direct-n-perm 1000`, `--direct-seed 1234`, `--direct-expr-csv`, and cache locations. Direct output folders contain `direct_receptors.csv`, `direct_genes.csv`, `agreement.csv` when an anchor is available, `summary.json`, and `provenance.json`.

Direct molecular inference uses two-sided BrainSMASH surrogate p values:

```text
p = (1 + number of |r_null| >= |r_obs|) / (n_null + 1)
```

These are labelled `p_surrogate`, not NCT spin-test p values. Single-run BH q values are computed across targets within each input × modality × profile. Occupied-unit counts and sparse-profile warnings are exported. Agreement is the Pearson correlation between direct and network-level target profiles. Recovery is the proportion of nominally significant map-level associations that are also nominally significant with the same sign at network level.

### Reusable surrogate caches

Surrogate caches are keyed by target-map content, distance matrix, grid/parcellation, surrogate count, seed, and AHBA mirroring. Matching caches are reused across input maps. If none exists, the first run generates and saves it. To require an existing exact cache without regeneration:

```bash
python mbct_cli.py analyze --input map.nii.gz --atlas EG17 \
    --direct --cache-only --null-cache direct_cache/ --out results/
```

`--cache-only` fails clearly when no exact cache is available; it does not fabricate inference.

The standalone equivalent is:

```bash
python direct_map_annotation.py --input map.nii.gz --network EG17:Default \
    --lr-mirror bidirectional --n-perm 1000 --seed 1234 \
    --null-cache direct_cache/ --out direct_results/
```

The default AHBA regeneration mode is `bidirectional`; use `--lr-mirror none` only for an explicitly labelled sensitivity analysis.

## Other commands

```bash
python mbct_cli.py atlases --space FSLMNI2mm
python mbct_cli.py label --coord 28 -8 8 --format json
python mbct_cli.py --version
```

## Annotation bundles

The supplied bundles contain numerical results, not placeholder data. The default `transcriptomics_mapping.json` is byte-identical to the supplied bidirectionally mirrored `transcriptomics_mapping_mirror.json`. No unmirrored sensitivity bundle is supplied. If an older unmirrored file is retained for a sensitivity analysis, label it explicitly and store it outside the default resource path so it cannot be loaded accidentally. Provenance records each loaded bundle's SHA-256 and metadata.

If a future bundle is explicitly marked `sample`, its output is marked `SAMPLE` and must not be reported as an empirical finding.

## Exit codes

- `0`: all requested stages succeeded;
- `1`: usage/input error;
- `2`: correspondence failure or a partial failure, including failed direct annotation. Successful correspondence outputs are retained and the failure is recorded in provenance.
