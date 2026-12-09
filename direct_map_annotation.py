#!/usr/bin/env python3
"""Direct map-, overlap-, and network-level PET/AHBA annotation for MBCT.

Map-level inference reuses BrainSMASH surrogates whenever a matching cache is
available. If no cache exists, the first run can generate and save one; use
--cache-only to forbid generation. The cache key covers target maps, distance
matrix, spatial grid, surrogate count, seed, and parcellation settings.

The empirical molecular p value is two-sided with the finite-sample correction:
p = (1 + #(|r_null| >= |r_obs|)) / (n_null + 1). This is not an NCT spin-test p.

Example:
    python direct_map_annotation.py --input map.nii.gz --network TY17:DefaultB \
        --out direct_results --null-cache direct_cache
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import os
import sys
from pathlib import Path

import numpy as np

from mbct_results import (SINGLE_RUN_FDR, SURROGATE_NULL, bh_adjust,
                          profile_agreement, read_json, sha256_file,
                          significance_fields, write_dict_csv)

RECEPTOR_MAPS = [
    ("GABAa", "dukart2018", "flumazenil", "3mm"),
    ("D1", "kaller2017", "sch23390", "3mm"),
    ("D2", "alarkurtti2015", "raclopride", "3mm"),
    ("SERT", "savli2012", "dasb", "3mm"),
    ("5HT1a", "savli2012", "way100635", "3mm"),
    ("5HT4", "beliveau2017", "sb207145", "1mm"),
    ("NET", "ding2010", "mrb", "1mm"),
    ("mGluR5", "smart2019", "abp688", "1mm"),
    ("CB1", "laurikainen2018", "fmpepd2", "1mm"),
    ("MOR", "kantonen2020", "carfentanil", "3mm"),
    ("VAChT", "aghourian2017", "feobv", "1mm"),
    ("SV2A", "finnema2016", "ucbj", "1mm"),
]
RECEPTOR_GENES = [
    ("GABAa", "GABRA1"), ("D1", "DRD1"), ("D2", "DRD2"),
    ("SERT", "SLC6A4"), ("5HT1a", "HTR1A"), ("5HT4", "HTR4"),
    ("NET", "SLC6A2"), ("mGluR5", "GRM5"), ("CB1", "CNR1"),
    ("MOR", "OPRM1"), ("VAChT", "SLC18A3"), ("SV2A", "SV2A"),
]


def pearson(a, b):
    a = np.asarray(a, float) - np.mean(a)
    b = np.asarray(b, float) - np.mean(b)
    denominator = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / denominator) if denominator > 0 else 0.0


def spin_p(profile, r_obs, surrogates):
    """Backward-compatible name; the result is a BrainSMASH surrogate p value."""
    if surrogates is None or len(surrogates) == 0:
        return None
    null_r = np.asarray([pearson(profile, s) for s in surrogates])
    from mbct_results import two_sided_surrogate_p
    return two_sided_surrogate_p(r_obs, null_r)


def occupancy(mask_flat, units):
    return np.asarray([mask_flat[u].mean() if len(u) else 0.0 for u in units])


def coarse_parcels(brain, block, min_vox):
    shape = brain.shape
    ii, jj, kk = np.indices(shape)
    parcel_index = ((ii // block).astype(np.int64) * 10_000_000
                    + (jj // block) * 10_000 + (kk // block)).ravel()
    brain_flat = brain.ravel()
    order = np.argsort(parcel_index, kind="stable")
    sorted_index = parcel_index[order]
    groups = np.split(order, np.where(np.diff(sorted_index) != 0)[0] + 1)
    parcels = []
    for group in groups:
        brain_group = group[brain_flat[group]]
        if brain_group.size >= min_vox:
            parcels.append(brain_group)
    return parcels


def centroid_distances(units, shape, affine):
    from scipy.spatial.distance import cdist
    centroids = np.zeros((len(units), 3))
    for i, unit in enumerate(units):
        vi, vj, vk = np.unravel_index(unit, shape)
        centroids[i] = (affine @ np.asarray([vi.mean(), vj.mean(), vk.mean(), 1.0]))[:3]
    return cdist(centroids, centroids)


def annotate(profiles, targets, surrogates, modality, input_name="", alpha=0.05,
             min_occupied_warning=5):
    """Create structured rows and adjust within each input/modality/profile."""
    rows = []
    warnings = []
    for label, profile in profiles.items():
        if profile.sum() == 0:
            continue
        occupied = int((profile > 0).sum())
        if occupied < min_occupied_warning:
            warnings.append(
                f"{modality}/{label}: only {occupied} occupied spatial units; "
                "the profile and its p values may be unstable")
        for name, vector in targets.items():
            r_obs = pearson(profile, vector)
            p_obs = spin_p(profile, r_obs, surrogates.get(name))
            rows.append({
                "input": input_name, "modality": modality, "profile": label,
                "target": name, "r": round(r_obs, 4),
                "p_surrogate": None if p_obs is None else round(p_obs, 4),
                "p": None if p_obs is None else round(p_obs, 4),
                "n_units_occupied": occupied, "n_units": len(profile),
                "alpha": alpha, "null_model": SURROGATE_NULL,
                "n_surrogates": (int(len(surrogates[name]))
                                 if surrogates.get(name) is not None else 0),
                "sparse_overlap_warning": occupied < min_occupied_warning,
                "fdr_family": f"input={input_name}; modality={modality}; profile={label}; targets={len(targets)}",
                "fdr_scope": SINGLE_RUN_FDR,
            })
    # Correct separately within the exact family declared on each row.  Map,
    # overlap, and network profiles are distinct families and must not be pooled.
    for label in profiles:
        family_rows = [row for row in rows if row["profile"] == label]
        q_values = bh_adjust([row["p_surrogate"] for row in family_rows])
        for row, q_value in zip(family_rows, q_values):
            row["q_bh_fdr"] = q_value
            row.update(significance_fields(row["p_surrogate"], q_value, alpha))
    return rows, warnings


def load_footprint(path, ref_img, threshold, use_abs, max_threshold=np.inf):
    import nibabel as nib
    from nilearn.image import resample_to_img
    image = nib.load(str(path))
    if image.ndim == 4:
        image = nib.Nifti1Image(np.asarray(image.dataobj)[..., 0], image.affine)
    if image.shape[:3] != ref_img.shape[:3] or not np.allclose(image.affine, ref_img.affine):
        image = resample_to_img(image, ref_img, interpolation="nearest")
    data = np.nan_to_num(np.asarray(image.get_fdata(), float))
    data = np.abs(data) if use_abs else data
    return ((data > threshold) & (data <= max_threshold)).ravel()


def load_network_mask(atlas_dir, names_dir, space, spec, ref_img):
    import nibabel as nib  # noqa: F401 - validates runtime dependency early
    from nilearn.image import resample_to_img
    from precompute_neurosynth import network_masks
    if not spec or ":" not in spec:
        raise ValueError("network must have the form ATLAS:NETWORK")
    abbreviation, network = spec.split(":", 1)
    hits = list((Path(atlas_dir) / space).glob(f"*/{abbreviation}.nii.gz"))
    if not hits:
        raise FileNotFoundError(f"Atlas {abbreviation} not found under {Path(atlas_dir) / space}")
    names_file = Path(names_dir) / abbreviation
    names = names_file.read_text().split() if names_file.exists() else [abbreviation]
    for _, name, mask_image in network_masks(hits[0], names):
        if name == network:
            mask = np.asarray(mask_image.get_fdata(), float)
            if mask.shape != ref_img.shape[:3]:
                mask = np.asarray(resample_to_img(
                    mask_image, ref_img, interpolation="nearest").get_fdata(), float)
            return (mask > 0).ravel()
    raise ValueError(f"Network '{network}' not in {abbreviation}. Available: {', '.join(names)}")


def _array_hash(array):
    contiguous = np.ascontiguousarray(array)
    return hashlib.sha256(contiguous.tobytes()).hexdigest()


def surrogate_cache(modality, targets, distances, args, Base, extra=None):
    """Load an exactly matching surrogate cache or generate and save one."""
    cache_dir = Path(args.null_cache).expanduser().resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)
    signature_data = {
        "modality": modality, "targets": {k: _array_hash(v) for k, v in sorted(targets.items())},
        "distances_sha256": _array_hash(distances), "n_perm": args.n_perm,
        "seed": args.seed, "extra": extra or {},
        "generator": "brainsmash.mapgen.base.Base",
    }
    signature = hashlib.sha256(json.dumps(
        signature_data, sort_keys=True).encode("utf-8")).hexdigest()
    cache_path = cache_dir / f"{modality}_surrogates_{signature[:16]}.npz"
    if cache_path.exists():
        with np.load(cache_path, allow_pickle=False) as cached:
            if all(name in cached for name in targets):
                print(f"   {modality}: reusing {cache_path.name}")
                return ({name: np.asarray(cached[name]) for name in targets},
                        {"path": str(cache_path), "signature": signature,
                         "status": "reused", "sha256": sha256_file(cache_path)})
    if args.cache_only:
        raise FileNotFoundError(
            f"No matching {modality} surrogate cache. Generation is disabled by --cache-only. "
            f"Expected signature {signature[:16]}.")
    print(f"   {modality}: generating {args.n_perm} surrogates per target (first use)...")
    surrogates = {name: np.asarray(Base(x=vector, D=distances, seed=args.seed)(n=args.n_perm))
                  for name, vector in targets.items()}
    temporary = cache_dir / f".{cache_path.stem}.tmp.npz"
    np.savez_compressed(temporary, **surrogates)
    os.replace(temporary, cache_path)
    (cache_dir / f"{cache_path.stem}.json").write_text(
        json.dumps(signature_data, indent=2, sort_keys=True), encoding="utf-8")
    return surrogates, {"path": str(cache_path), "signature": signature,
                        "status": "generated", "sha256": sha256_file(cache_path)}


def run_pet(profiles_vox, ref_img, args, Base):
    import nibabel as nib
    from neuromaps.datasets import fetch_annotation
    from nilearn.image import resample_to_img
    os.makedirs(args.cache_neuromaps, exist_ok=True)
    receptor_voxels = {}
    fetch_warnings = []
    for system, source, descriptor, resolution in RECEPTOR_MAPS:
        try:
            path = fetch_annotation(source=source, desc=descriptor, space="MNI152",
                                    res=resolution, data_dir=args.cache_neuromaps, verbose=0)
            image = nib.load(path) if isinstance(path, (str, os.PathLike)) else path
            image = resample_to_img(image, ref_img, interpolation="linear")
            receptor_voxels[system] = np.asarray(image.get_fdata(), float).ravel()
        except Exception as exc:
            fetch_warnings.append(f"{system}: fetch failed ({str(exc)[:160]}); skipped")
    if not receptor_voxels:
        raise RuntimeError("No receptor maps available; check the neuromaps cache/internet.")
    shape = ref_img.shape[:3]
    brain = np.ones(int(np.prod(shape)), bool)
    for vector in receptor_voxels.values():
        brain &= np.isfinite(vector) & (vector != 0)
    parcels = coarse_parcels(brain.reshape(shape), args.block, args.min_vox)
    print(f"   PET: {len(parcels)} coarse parcels")
    targets = {name: np.asarray([vector[group].mean() for group in parcels])
               for name, vector in receptor_voxels.items()}
    surrogates, cache_info = {}, None
    if args.n_perm > 0:
        distances = centroid_distances(parcels, shape, ref_img.affine)
        surrogates, cache_info = surrogate_cache(
            "pet", targets, distances, args, Base,
            {"block": args.block, "min_vox": args.min_vox, "shape": shape})
    profiles = {name: occupancy(mask, parcels) for name, mask in profiles_vox.items()}
    rows, warnings = annotate(profiles, targets, surrogates, "pet", args.input_name,
                              args.alpha, args.min_occupied_warning)
    return rows, len(parcels), cache_info, fetch_warnings + warnings


def run_genes(profiles_vox, ref_img, args, Base, outdir):
    import abagen
    import nibabel as nib
    import pandas as pd
    from nilearn.image import resample_to_img
    fetched = abagen.fetch_desikan_killiany()
    dk_path = str(fetched["image"] if isinstance(fetched, dict) else fetched)
    shape = ref_img.shape[:3]
    dk = np.asarray(resample_to_img(nib.load(dk_path), ref_img,
                                    interpolation="nearest").get_fdata()).astype(int)
    region_ids = sorted(int(value) for value in np.unique(dk) if value > 0)
    units = [np.flatnonzero((dk == region_id).ravel()) for region_id in region_ids]
    print(f"   Genes: {len(region_ids)} DK regions")

    expression_source = None
    cached_expression = Path(args.null_cache).expanduser().resolve() / f"ahba_expression_{args.lr_mirror}.csv"
    if args.expr_csv and Path(args.expr_csv).exists():
        expression_source = Path(args.expr_csv)
    elif cached_expression.exists():
        expression_source = cached_expression
    if expression_source is not None:
        frame = pd.read_csv(expression_source, index_col=0)
        print(f"   Genes: expression matrix loaded from {expression_source}")
    else:
        mirror = None if args.lr_mirror == "none" else args.lr_mirror
        print(f"   Genes: running abagen (lr_mirror={mirror}); this may take several minutes...")
        frame = abagen.get_expression_data(
            dk_path, probe_selection="diff_stability", donor_probes="aggregate",
            sample_norm="srs", gene_norm="srs", region_agg="donors", agg_metric="mean",
            missing="centroids", lr_mirror=mirror,
            data_dir=str(Path(args.cache_ahba).expanduser().resolve()), verbose=0)
        keep = [gene for _, gene in RECEPTOR_GENES if gene in frame.columns]
        frame = frame[keep]
        expression_source = outdir / "ahba_expression.csv"
        frame.to_csv(expression_source)
        cached_expression.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(cached_expression)
        print(f"   Genes: saved expression matrix for reuse")
    frame.index = frame.index.astype(int)
    frame = frame.reindex(region_ids)
    targets = {}
    for _, gene in RECEPTOR_GENES:
        if gene in frame.columns:
            vector = frame[gene].to_numpy(float)
            if np.isnan(vector).any():
                vector = np.where(np.isfinite(vector), vector, np.nanmean(vector))
            targets[gene] = vector
    if not targets:
        raise RuntimeError("None of the 12 queried receptor genes survived expression processing.")
    surrogates, cache_info = {}, None
    if args.n_perm > 0:
        distances = centroid_distances(units, shape, ref_img.affine)
        surrogates, cache_info = surrogate_cache(
            "genes", targets, distances, args, Base,
            {"region_ids": region_ids, "lr_mirror": args.lr_mirror,
             "expression_sha256": sha256_file(expression_source)})
    profiles = {name: occupancy(mask, units) for name, mask in profiles_vox.items()}
    rows, warnings = annotate(profiles, targets, surrogates, "genes", args.input_name,
                              args.alpha, args.min_occupied_warning)
    metadata = {"n_regions": len(region_ids), "lr_mirror": args.lr_mirror,
                "expression_source": str(expression_source),
                "expression_sha256": sha256_file(expression_source),
                "genes_queried": [g for _, g in RECEPTOR_GENES],
                "genes_available": list(targets),
                "genes_missing_after_processing": [g for _, g in RECEPTOR_GENES if g not in targets]}
    return rows, metadata, cache_info, warnings


def print_side_by_side(title, rows, alpha):
    profiles = [p for p in ("map", "overlap", "network")
                if any(row["profile"] == p for row in rows)]
    targets = sorted({row["target"] for row in rows},
                     key=lambda target: -max(abs(row["r"]) for row in rows if row["target"] == target))
    lookup = {(row["profile"], row["target"]): row for row in rows}
    print(f"\n{title}")
    print("  " + "target".ljust(9) + "".join(f"{p:>25}" for p in profiles))
    for target in targets:
        cells = []
        for profile in profiles:
            row = lookup.get((profile, target))
            if row is None:
                cells.append(f"{'—':>25}")
                continue
            p_value = row["p_surrogate"]
            star = "*" if row["nominal_significant"] else " "
            q_text = "" if row["q_bh_fdr"] is None else f" q={row['q_bh_fdr']:.3f}"
            p_text = "" if p_value is None else f" p={p_value:.3f}"
            cells.append(f"{row['r']:+.2f}{p_text}{q_text}{star}".rjust(25))
        print("  " + target.ljust(9) + "".join(cells))
    print(f"  (* nominal p < {alpha}; q is the documented single-run BH-FDR)")


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--input", required=True, help="input NIfTI map in the atlas space")
    parser.add_argument("--threshold", type=float, default=0.0,
                        help="footprint lower bound: value > threshold")
    parser.add_argument("--max-threshold", type=float, default=np.inf,
                        help="footprint upper bound: value <= max-threshold")
    parser.add_argument("--abs", action="store_true", help="threshold absolute values")
    parser.add_argument("--network", default=None,
                        help="ATLAS:NETWORK for overlap and network profiles")
    parser.add_argument("--atlas-dir", default=None)
    parser.add_argument("--names-dir", default=None)
    parser.add_argument("--space", default="FSLMNI2mm")
    parser.add_argument("--modules", default="pet,genes", help="pet, genes, or pet,genes")
    parser.add_argument("--n-perm", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=1234)
    parser.add_argument("--block", type=int, default=4)
    parser.add_argument("--min-vox", type=int, default=6)
    parser.add_argument("--lr-mirror", default="bidirectional",
                        choices=["bidirectional", "leftright", "rightleft", "none"])
    parser.add_argument("--expr-csv", default=None, help="reuse an expression matrix")
    parser.add_argument("--cache-neuromaps", default="neuromaps_cache")
    parser.add_argument("--cache-ahba", default="ahba_cache")
    parser.add_argument("--null-cache", default="direct_cache",
                        help="reusable PET/AHBA spatial-surrogate cache directory")
    parser.add_argument("--cache-only", action="store_true",
                        help="fail rather than generate a missing surrogate cache")
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--min-occupied-warning", type=int, default=5,
                        help="warn below this many occupied units (diagnostic, not a significance rule)")
    parser.add_argument("--out", default="direct_annotation")
    return parser


def run_analysis(args):
    """Run direct annotation programmatically; return structured rows and paths."""
    import nibabel as nib
    from precompute_neurosynth import autodetect_atlas_dir
    if args.n_perm < 0:
        raise ValueError("n-perm must be >= 0")
    if not 0 < args.alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    args.input_name = Path(args.input).name
    atlas_dir = Path(args.atlas_dir) if args.atlas_dir else autodetect_atlas_dir()
    if atlas_dir is None or not Path(atlas_dir).is_dir():
        raise FileNotFoundError("Atlas directory not found; pass --atlas-dir.")
    atlas_dir = Path(atlas_dir)
    names_dir = Path(args.names_dir) if args.names_dir else atlas_dir.parent / "network_names"
    outdir = Path(args.out).expanduser().resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    Base = None
    if args.n_perm > 0:
        from brainsmash.mapgen.base import Base
    sample = next((atlas_dir / args.space).glob("*/*.nii.gz"), None)
    if sample is None:
        raise FileNotFoundError(f"No atlases under {atlas_dir / args.space}")
    reference = nib.load(str(sample))
    ref_img = nib.Nifti1Image(np.zeros(reference.shape[:3]), reference.affine)
    footprint = load_footprint(args.input, ref_img, args.threshold, args.abs,
                               args.max_threshold)
    print(f"Input footprint: {int(footprint.sum())} voxels in ({args.threshold}, {args.max_threshold}]")
    if footprint.sum() == 0:
        raise ValueError("Empty footprint; check threshold settings.")
    profiles = {"map": footprint}
    voxel_dice = None
    if args.network:
        network = load_network_mask(atlas_dir, names_dir, args.space, args.network, ref_img)
        intersection = footprint & network
        denominator = int(footprint.sum()) + int(network.sum())
        voxel_dice = 2 * int(intersection.sum()) / denominator if denominator else 0.0
        print(f"Network {args.network}: overlap {int(intersection.sum())} voxels; voxel Dice={voxel_dice:.3f}")
        if intersection.sum():
            profiles["overlap"] = intersection
        profiles["network"] = network
    modules = {module.strip().lower() for module in args.modules.split(",") if module.strip()}
    if not modules or not modules <= {"pet", "genes"}:
        raise ValueError("modules must be pet, genes, or pet,genes")
    provenance = {
        "tool": "MBCT direct annotation", "run_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "input": str(Path(args.input).resolve()), "input_sha256": sha256_file(args.input),
        "settings": {key: value for key, value in vars(args).items()
                     if isinstance(value, (str, int, float, bool, type(None)))},
        "p_value_convention": SURROGATE_NULL,
        "fdr_scope": SINGLE_RUN_FDR,
        "network_voxel_dice_on_direct_grid": voxel_dice,
        "versions": {package: _package_version(package)
                     for package in ("abagen", "brainsmash", "neuromaps", "nibabel", "nilearn", "numpy")},
        "interpretation": "Spatial annotation and hypothesis generation; not causal or patient-specific molecular inference.",
    }
    all_rows, all_agreement, warnings = {}, [], []
    if "pet" in modules:
        print("\nModule 3 (PET receptors, direct)")
        pet_rows, n_parcels, cache, pet_warnings = run_pet(profiles, ref_img, args, Base)
        all_rows["pet"] = pet_rows
        write_dict_csv(outdir / "direct_receptors.csv", pet_rows)
        provenance["pet"] = {"units": "coarse cubic parcels", "n_units": n_parcels,
                             "block": args.block, "min_vox": args.min_vox, "surrogate_cache": cache}
        warnings.extend(pet_warnings)
        print_side_by_side("PET receptor associations (BrainSMASH p_surrogate)", pet_rows, args.alpha)
    if "genes" in modules:
        print("\nModule 4 (AHBA receptor genes, direct)")
        gene_rows, gene_meta, cache, gene_warnings = run_genes(profiles, ref_img, args, Base, outdir)
        all_rows["genes"] = gene_rows
        write_dict_csv(outdir / "direct_genes.csv", gene_rows)
        gene_meta["surrogate_cache"] = cache
        provenance["genes"] = gene_meta
        warnings.extend(gene_warnings)
        print_side_by_side("Receptor-gene associations (BrainSMASH p_surrogate)", gene_rows, args.alpha)
    if args.network:
        atlas, network = args.network.split(":", 1)
        for modality, filename in (("pet", "neurotransmitter_mapping.json"),
                                   ("genes", "transcriptomics_mapping.json")):
            if modality not in all_rows:
                continue
            bundle_path = Path(__file__).resolve().parent / "data" / filename
            if bundle_path.exists():
                bundle = read_json(bundle_path)
                agreement = profile_agreement(all_rows[modality], bundle, atlas, network,
                                              modality, args.alpha)
                all_agreement.extend(agreement)
                provenance.setdefault("network_bundles", {})[modality] = {
                    "path": str(bundle_path), "sha256": sha256_file(bundle_path)}
    if all_agreement:
        write_dict_csv(outdir / "agreement.csv", all_agreement)
    provenance["warnings"] = warnings
    provenance["outputs"] = [str(path) for path in sorted(outdir.glob("*")) if path.is_file()]
    provenance["outputs"] += [str(outdir / "provenance.json"), str(outdir / "summary.json")]
    (outdir / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    (outdir / "summary.json").write_text(json.dumps({
        "provenance": str(outdir / "provenance.json"),
        "n_rows": {key: len(value) for key, value in all_rows.items()},
        "agreement": all_agreement, "warnings": warnings}, indent=2), encoding="utf-8")
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    print(f"\nWrote results to {outdir}")
    return {"status": "success", "out_dir": str(outdir), "rows": all_rows,
            "agreement": all_agreement, "warnings": warnings, "provenance": provenance}


def _package_version(package):
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None


def main(argv=None):
    args = build_parser().parse_args(argv)
    result = run_analysis(args)
    return 0 if result["status"] == "success" else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
