#!/usr/bin/env python3
"""MBCT command-line interface for network correspondence and spatial annotation.

Outputs separate numerical correspondence, network-annotation, direct-annotation,
agreement, and provenance files. Missing inference remains empty/unavailable.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from mbct_results import (annotation_records, correspondence_records,
                          format_annotation, read_json, select_top_network,
                          sha256_file, write_dict_csv)

__version__ = "1.2.1"
os.environ.setdefault("MPLBACKEND", "Agg")


def info(message):
    print(message, file=sys.stderr)


def warn(message):
    print(f"WARNING: {message}", file=sys.stderr)


def die(message, code=1):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(code)


def _bundle_path(name):
    candidates = []
    try:
        from paths import resource_dir, user_data_dir
        for base in (resource_dir(), user_data_dir()):
            candidates += [Path(base) / "data" / name, Path(base) / name]
    except Exception:
        pass
    here = Path(__file__).resolve().parent
    candidates += [here / "data" / name, here / name]
    return next((path for path in candidates if path.exists()), None)


def load_bundle(name):
    """Return (data, is_sample, path, error) without replacing missing values."""
    path = _bundle_path(name)
    if path is None:
        return None, False, None, "not found"
    try:
        data = read_json(path)
    except Exception as exc:
        return None, False, path, str(exc)
    meta = data.get("_meta", {}) if isinstance(data, dict) else {}
    is_sample = bool(isinstance(meta, dict) and meta.get("sample"))
    if not is_sample and isinstance(data, dict):
        is_sample = any(key != "_meta" and isinstance(value, dict) and value.get("sample")
                        for key, value in data.items())
    return data, is_sample, path, None


def annotations_for(bundle, atlas, network):
    from mbct_results import annotation_entry
    return annotation_entry(bundle, atlas, network)


def cmd_atlases(args):
    try:
        from nct_application.cbig_config import CBIGConfig
    except Exception as exc:
        die(f"could not import the analysis engine: {exc}", 2)
    atlas_dir = CBIGConfig.get_atlas_dir()
    if not atlas_dir:
        die("no atlas directory found; install reference data or configure it in the UI", 2)
    root = Path(atlas_dir) / "atlases"
    if not root.is_dir():
        die(f"atlas folder not found under {atlas_dir}", 2)
    spaces = sorted(path.name for path in root.iterdir() if path.is_dir())
    if args.space:
        if args.space not in spaces:
            die(f"unknown space '{args.space}'. Available: {', '.join(spaces)}")
        spaces = [args.space]
    for space in spaces:
        print(f"\n{space}")
        for group in sorted((root / space).iterdir()):
            if group.is_dir():
                codes = sorted(file.name.split(".")[0] for file in group.glob("*.nii*"))
                if codes:
                    print(f"  {group.name:<14} {', '.join(codes)}")
    return 0


def cmd_label(args):
    x, y, z = args.coord
    out = {"x": x, "y": y, "z": z}
    try:
        import anatomy_lookup as anat
        gray = anat.label_at_mni(x, y, z) or {}
        out["gray_matter"] = gray.get("region", "—")
        out["brodmann"] = gray.get("brodmann", "—")
    except Exception as exc:
        warn(f"gray-matter lookup unavailable: {exc}")
    try:
        import whitematter_lookup as wml
        white = wml.wm_label_at_mni(x, y, z) or {}
        out["white_matter_region"] = white.get("region", "—")
        out["white_matter_tract"] = white.get("tract", "—")
        out["tract_probabilities"] = [{"tract": n, "percent": p}
                                      for n, p in wml.wm_tract_probs_at_mni(x, y, z, top=3)]
    except Exception as exc:
        warn(f"white-matter lookup unavailable: {exc}")
    if args.format == "json":
        print(json.dumps(out, indent=2))
    else:
        print(f"MNI ({x}, {y}, {z})")
        print(f"  Gray matter    : {out.get('gray_matter', '—')} [{out.get('brodmann', '—')}]")
        print(f"  White matter   : {out.get('white_matter_region', '—')}")
        for tract in out.get("tract_probabilities", []):
            print(f"    {tract['tract']} ({tract['percent']:.0f}%)")
    return 0


def _analyze_one(path, args):
    from nct_application.application import NCTApplication
    info(f"→ {Path(path).name}")
    app = NCTApplication()
    app.set_input_file(str(path))
    data_config = {"Data_Name": Path(path).stem.replace(".nii", ""),
                   "Data_Type": args.data_type, "Data_Threshold": args.threshold}
    result = app.analyze_gray_matter(selected_atlas=args.atlas, data_config=data_config)
    if result.get("status") != "success":
        return {"input": str(path), "status": "error",
                "message": result.get("message", "analysis failed")}
    result["correspondence_records"] = correspondence_records(
        result, input_name=Path(path).name, alpha=args.alpha)
    return {"input": str(path), "status": "success", "result": result,
            "atlas_dir": (str(app.cbig.atlas_data_dir / "atlases")
                          if app.cbig is not None else None)}


def _run_direct(path, analysis, args, outdir):
    """Invoke the shared direct implementation; preserve network results on failure."""
    from direct_map_annotation import build_parser, run_analysis
    result = analysis["result"]
    correspondence = result["correspondence_records"]
    selected = None
    if args.direct_network:
        selected = args.direct_network
    else:
        top = select_top_network(correspondence, args.alpha)
        if top is not None:
            selected = f"{args.atlas}:{top['network']}"
        else:
            warn(f"{Path(path).name}: no nominally significant top network; "
                 "direct map-level analysis will run without overlap/network profiles")
    direct_out = (Path(args.direct_out) if args.direct_out else
                  outdir / f"{Path(path).stem.replace('.nii', '')}_direct")
    tokens = ["--input", str(path), "--out", str(direct_out),
              "--modules", args.direct_modules, "--n-perm", str(args.direct_n_perm),
              "--seed", str(args.direct_seed), "--alpha", str(args.alpha),
              "--null-cache", args.null_cache,
              "--cache-neuromaps", args.cache_neuromaps,
              "--cache-ahba", args.cache_ahba, "--space", result.get("brain_space", "FSLMNI2mm")]
    if analysis.get("atlas_dir"):
        tokens += ["--atlas-dir", analysis["atlas_dir"]]
    if selected:
        tokens += ["--network", selected]
    if args.direct_expr_csv:
        tokens += ["--expr-csv", args.direct_expr_csv]
    if args.cache_only:
        tokens += ["--cache-only"]
    # Match the Metric/Soft footprint range used for correspondence.
    try:
        threshold = args.threshold.strip().lstrip("[").rstrip("]")
        low, high = [part.strip() for part in threshold.split(",", 1)]
        tokens += ["--threshold", low, "--max-threshold", high]
    except Exception:
        warn(f"{Path(path).name}: could not parse correspondence threshold; direct default [0, Inf] used")
    direct_args = build_parser().parse_args(tokens)
    direct_result = run_analysis(direct_args)
    direct_result["selected_network"] = selected
    return direct_result


def cmd_analyze(args):
    paths = sorted(glob.glob(args.input)) if any(c in args.input for c in "*?[") else [args.input]
    paths = [path for path in paths if Path(path).exists()]
    if not paths:
        die(f"no input files matched '{args.input}'")
    if args.direct and not args.out and not args.direct_out:
        die("--direct requires --out (or an explicit --direct-out) so results are not hidden on stdout")
    if args.direct_out and len(paths) != 1:
        die("--direct-out is only valid for one input; use --out for batch processing")
    outdir = Path(args.out).expanduser().resolve() if args.out else None
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)

    bundle_specs = (("neurosynth", "neurosynth_decoding.json"),
                    ("neurotransmitter", "neurotransmitter_mapping.json"),
                    ("transcriptomics", "transcriptomics_mapping.json"))
    bundles, bundle_provenance = {}, {}
    if not args.no_annotations:
        for label, filename in bundle_specs:
            data, is_sample, path, error = load_bundle(filename)
            if data is None:
                warn(f"{filename}: {error}; {label} annotations omitted")
                continue
            if is_sample:
                warn(f"{filename} contains SAMPLE values; never report them as empirical findings")
            bundles[label] = {"data": data, "sample": is_sample, "path": path}
            bundle_provenance[label] = {
                "path": str(path.resolve()), "sha256": sha256_file(path),
                "sample": is_sample, "metadata": data.get("_meta", {})}

    correspondence, annotations, legacy_rows = [], [], []
    direct_outputs, failures = [], []
    for path in paths:
        try:
            analysis = _analyze_one(path, args)
        except Exception as exc:
            analysis = {"input": str(path), "status": "error", "message": str(exc)}
        if analysis["status"] != "success":
            failures.append({"input": str(path), "stage": "correspondence",
                             "message": analysis["message"]})
            warn(f"{Path(path).name}: {analysis['message']}")
            continue
        result = analysis["result"]
        corr_rows = result.get("correspondence_records") or correspondence_records(
            result, input_name=Path(path).name, alpha=args.alpha)
        result["correspondence_records"] = corr_rows
        correspondence.extend(corr_rows)
        ann_rows = []
        if not args.no_annotations:
            for label, bundle in bundles.items():
                modality = {"neurotransmitter": "pet", "transcriptomics": "genes"}.get(label, label)
                rows = annotation_records(
                    bundle["data"], args.atlas, result.get("networks", []), modality,
                    input_name=Path(path).name, alpha=args.alpha,
                    source="SAMPLE" if bundle["sample"] else "precomputed",
                    source_sha256=bundle_provenance[label]["sha256"])
                for row in rows:
                    row["bundle"] = label
                ann_rows.extend(rows)
            annotations.extend(ann_rows)
        annotation_lookup = {}
        for row in ann_rows:
            annotation_lookup.setdefault((row["network"], row["bundle"]), []).append(row)
        for corr in corr_rows:
            legacy = dict(corr)
            legacy["p_value"] = corr["p_nct_spin"]  # explicit legacy alias
            for label in bundles:
                matching = annotation_lookup.get((corr["network"], label), [])
                annotation = [[r["target"], r["r"], r["p_surrogate"]] for r in matching]
                legacy[label] = format_annotation(annotation, args.top, args.alpha)
                legacy[f"{label}_source"] = "SAMPLE" if bundles[label]["sample"] else "precomputed"
            legacy_rows.append(legacy)
        if args.direct:
            try:
                direct = _run_direct(path, analysis, args, outdir)
                direct_outputs.append({"input": str(path), "status": "success",
                                       "out_dir": direct["out_dir"],
                                       "selected_network": direct["selected_network"],
                                       "n_rows": {key: len(value) for key, value in direct["rows"].items()},
                                       "agreement": direct["agreement"]})
            except Exception as exc:
                failures.append({"input": str(path), "stage": "direct", "message": str(exc)})
                direct_outputs.append({"input": str(path), "status": "error", "message": str(exc)})
                warn(f"{Path(path).name}: direct annotation failed ({exc}); "
                     "network-correspondence results remain valid and were retained")
    if not correspondence:
        die("no successful network-correspondence analyses", 2)

    provenance = {
        "tool": "MBCT CLI", "version": __version__,
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "command": ["mbct_cli.py"] + sys.argv[1:],
        "settings": {key: value for key, value in vars(args).items() if key != "func"},
        "atlas": args.atlas, "n_inputs": len(paths),
        "n_correspondence_succeeded": len(paths) - sum(f["stage"] == "correspondence" for f in failures),
        "failures": failures, "annotation_bundles": bundle_provenance,
        "inputs": [{"path": str(Path(path).resolve()), "sha256": sha256_file(path)} for path in paths],
        "nct": {"reference_default_rotations": 1000,
                "runtime_rotations": "external CBIG reference configuration; not asserted by this wrapper",
                "p_value": "NCT empirical spin-test proportion; MBCT adds no +1"},
        "molecular": {"p_value": "two-sided BrainSMASH surrogate empirical p with +1",
                      "fdr": "single-run families are written per row; broader grouped corrections require a separate analysis"},
        "direct_outputs": direct_outputs,
        "interpretation": "Spatial annotation, comparison, and hypothesis generation; not causal or patient-specific molecular inference.",
    }
    payload = {"_provenance": provenance, "correspondence": correspondence,
               "network_annotations": annotations, "direct": direct_outputs}
    if args.format == "json" and not outdir:
        print(json.dumps(payload, indent=2))
    elif not outdir:
        columns = list(dict.fromkeys(key for row in legacy_rows for key in row))
        writer = csv.DictWriter(sys.stdout, fieldnames=columns)
        writer.writeheader()
        writer.writerows(legacy_rows)
    if outdir:
        write_dict_csv(outdir / "mbct_results.csv", legacy_rows)
        write_dict_csv(outdir / "correspondence.csv", correspondence)
        write_dict_csv(outdir / "network_annotations.csv", annotations)
        (outdir / "mbct_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        (outdir / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
        info(f"wrote structured results to {outdir}")
    info(f"done: {provenance['n_correspondence_succeeded']}/{len(paths)} correspondence analyses succeeded; "
         f"{len(direct_outputs)} direct analyses attempted")
    return 2 if failures else 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="mbct", description="MBCT — reproducible multiscale brain-map annotation",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=f"MBCT CLI {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze", help="correspondence and annotation for one or more maps")
    analyze.add_argument("--input", required=True, help="NIfTI file or glob")
    analyze.add_argument("--atlas", required=True, help="reference atlas code")
    analyze.add_argument("--data-type", default="Metric", choices=["Metric", "Hard", "Soft"])
    analyze.add_argument("--threshold", default="[0, Inf]", help="Metric/Soft footprint range")
    analyze.add_argument("--top", type=int, default=10, help="formatted terms in legacy output; numerical exports retain all")
    analyze.add_argument("--alpha", type=float, default=0.05, help="nominal and FDR significance threshold")
    analyze.add_argument("--no-annotations", action="store_true")
    analyze.add_argument("--format", default="csv", choices=["csv", "json"])
    analyze.add_argument("--out", help="output directory (default: stdout)")
    analyze.add_argument("--direct", action="store_true", help="also run map/overlap-level PET/AHBA annotation")
    analyze.add_argument("--direct-modules", default="pet,genes", choices=["pet", "genes", "pet,genes"])
    analyze.add_argument("--direct-network", default=None, help="ATLAS:NETWORK; default is highest-Dice nominal network")
    analyze.add_argument("--direct-out", default=None, help="direct output directory (single input only)")
    analyze.add_argument("--direct-n-perm", type=int, default=1000)
    analyze.add_argument("--direct-seed", type=int, default=1234)
    analyze.add_argument("--null-cache", default="direct_cache", help="reusable spatial-surrogate cache")
    analyze.add_argument("--cache-only", action="store_true", help="never generate missing direct surrogates")
    analyze.add_argument("--cache-neuromaps", default="neuromaps_cache")
    analyze.add_argument("--cache-ahba", default="ahba_cache")
    analyze.add_argument("--direct-expr-csv", default=None)
    analyze.set_defaults(func=cmd_analyze)
    atlases = sub.add_parser("atlases", help="list available reference atlases")
    atlases.add_argument("--space", help="restrict to one stereotaxic space")
    atlases.set_defaults(func=cmd_atlases)
    label = sub.add_parser("label", help="anatomical labels at an MNI coordinate")
    label.add_argument("--coord", nargs=3, type=float, required=True, metavar=("X", "Y", "Z"))
    label.add_argument("--format", default="text", choices=["text", "json"])
    label.set_defaults(func=cmd_label)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        die("interrupted", 1)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        die(str(exc), 2)


if __name__ == "__main__":
    sys.exit(main())
