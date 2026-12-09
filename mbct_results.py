"""Shared, structured results and statistical helpers for the MBCT CLI and UI.

This module deliberately has no GUI, NIfTI, CBIG, or pandas dependency.  It is
safe to import for parser smoke tests and for headless result post-processing.
No function in this module imputes a missing p value.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

NCT_NULL = "NCT surface spin test; empirical proportion as returned by CBIG (no BrainSMASH-style +1 added by MBCT)"
SURROGATE_NULL = "BrainSMASH variogram-matched spatial surrogates; two-sided empirical p=(1+#(|r_null|>=|r_obs|))/(n_null+1)"
SINGLE_RUN_FDR = (
    "single-run Benjamini-Hochberg FDR over available tests within the stated "
    "input/atlas/modality family; no broader grouped correction is applied"
)


def finite_float(value):
    """Return a finite float, or None for missing/non-numeric/non-finite input."""
    if value is None or isinstance(value, bool):
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def bh_adjust(p_values):
    """Benjamini-Hochberg adjustment, preserving None and input order.

    Only available finite p values in [0, 1] form the correction family.  The
    returned q values are monotone in the corresponding ordered p values.
    """
    vals = [finite_float(p) for p in p_values]
    valid = [(i, p) for i, p in enumerate(vals) if p is not None and 0 <= p <= 1]
    out = [None] * len(vals)
    if not valid:
        return out
    ordered = sorted(valid, key=lambda item: (item[1], item[0]))
    m = len(ordered)
    running = 1.0
    for rank_from_end, (idx, p) in enumerate(reversed(ordered), 1):
        rank = m - rank_from_end + 1
        running = min(running, p * m / rank)
        out[idx] = min(1.0, max(0.0, running))
    return out


def two_sided_surrogate_p(r_obs, null_correlations):
    """Two-sided spatial-surrogate p value with the finite-sample +1 correction."""
    r_obs = finite_float(r_obs)
    if r_obs is None:
        return None
    null = [finite_float(r) for r in null_correlations]
    null = [r for r in null if r is not None]
    if not null:
        return None
    exceed = sum(abs(r) >= abs(r_obs) for r in null)
    return float((exceed + 1) / (len(null) + 1))


def significance_fields(p_value, q_value, alpha=0.05):
    alpha = finite_float(alpha)
    if alpha is None or not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    p_value = finite_float(p_value)
    q_value = finite_float(q_value)
    return {
        "nominal_significant": None if p_value is None else p_value < alpha,
        "fdr_significant": None if q_value is None else q_value < alpha,
        "inference_status": "available" if p_value is not None else "unavailable",
    }


def correspondence_records(results, input_name="", alpha=0.05):
    """Convert one application result into one complete row per network.

    Missing p values never remove a network and never become a constant.
    Single-run FDR is across networks for this input and atlas only.
    """
    networks = list(results.get("networks") or [])
    overlaps = list(results.get("overlaps") or [])
    p_values = list(results.get("p_values") or [])
    metric = results.get("overlap_metric", "Dice")
    atlas = results.get("atlas_code") or results.get("atlas") or ""
    clean_p = [finite_float(p_values[i]) if i < len(p_values) else None
               for i in range(len(networks))]
    clean_q = bh_adjust(clean_p)
    rows = []
    for i, network in enumerate(networks):
        overlap = finite_float(overlaps[i]) if i < len(overlaps) else None
        row = {
            "input": input_name,
            "atlas": atlas,
            "network": network,
            "overlap": overlap,
            "metric": metric,
            "p_nct_spin": clean_p[i],
            "q_nct_bh_fdr": clean_q[i],
            "alpha": alpha,
            "null_model": NCT_NULL,
            "n_rotations": finite_float(results.get("n_rotations")),
            "rotation_setting": results.get(
                "rotation_setting",
                "controlled by the installed CBIG reference configuration; not set by this wrapper",
            ),
            "fdr_family": f"input={input_name}; atlas={atlas}; networks={len(networks)}",
            "fdr_scope": SINGLE_RUN_FDR,
        }
        row.update(significance_fields(clean_p[i], clean_q[i], alpha))
        rows.append(row)
    return rows


def select_top_network(rows, alpha=0.05):
    """Highest-overlap network among nominally significant NCT correspondences."""
    eligible = [r for r in rows
                if r.get("nominal_significant") is True
                and finite_float(r.get("overlap")) is not None]
    if not eligible:
        return None
    return max(eligible, key=lambda r: finite_float(r.get("overlap")))


def annotation_entry(bundle, atlas, network):
    if not isinstance(bundle, dict):
        return None
    entry = bundle.get(str(atlas))
    if not isinstance(entry, dict):
        return None
    for key in (network, str(network)):
        if key in entry:
            return entry[key]
    networks = entry.get("networks")
    return networks.get(str(network)) if isinstance(networks, dict) else None


def normalize_annotation(annotation):
    """Normalize list/dict bundle entries without changing their numeric values."""
    if isinstance(annotation, dict):
        annotation = (annotation.get("terms") or annotation.get("top")
                      or annotation.get("items") or annotation.get("values") or [])
    if not isinstance(annotation, list):
        return []
    records = []
    for rec in annotation:
        if isinstance(rec, dict):
            target = rec.get("target") or rec.get("name") or rec.get("term") or rec.get("gene")
            coefficient = rec.get("r", rec.get("value"))
            p_value = rec.get("p_surrogate", rec.get("p", rec.get("p_spin")))
        elif isinstance(rec, (list, tuple)):
            target = rec[0] if rec else None
            coefficient = rec[1] if len(rec) > 1 else None
            p_value = rec[2] if len(rec) > 2 else None
        else:
            continue
        if target is None:
            continue
        records.append({"target": str(target), "r": finite_float(coefficient),
                        "p_surrogate": finite_float(p_value)})
    return records


def _bundle_n_surrogates(bundle):
    meta = bundle.get("_meta", {}) if isinstance(bundle, dict) else {}
    text = " ".join(str(meta.get(k, "")) for k in ("null", "surrogates"))
    import re
    match = re.search(r"(?:n_perm|n)\s*=\s*(\d+)", text)
    return int(match.group(1)) if match else None


def annotation_records(bundle, atlas, networks, modality, input_name="",
                       alpha=0.05, source="precomputed", source_sha256=None):
    """Return all available numerical network-target records for selected networks."""
    rows = []
    for network in networks:
        for rec in normalize_annotation(annotation_entry(bundle, atlas, network)):
            rows.append({
                "input": input_name, "atlas": atlas, "network": network,
                "modality": modality, "target": rec["target"], "r": rec["r"],
                "p_surrogate": rec["p_surrogate"],
                "alpha": alpha, "source": source, "source_sha256": source_sha256,
                "null_model": SURROGATE_NULL if rec["p_surrogate"] is not None else "not applicable / unavailable",
                "n_surrogates": _bundle_n_surrogates(bundle),
                "fdr_family": f"input={input_name}; atlas={atlas}; modality={modality}; all available network-target tests",
                "fdr_scope": SINGLE_RUN_FDR,
            })
    q_values = bh_adjust([r["p_surrogate"] for r in rows])
    for row, q_value in zip(rows, q_values):
        row["q_bh_fdr"] = q_value
        row.update(significance_fields(row["p_surrogate"], q_value, alpha))
    return rows


def format_annotation(annotation, top=10, alpha=0.05):
    records = normalize_annotation(annotation)[:max(0, int(top))]
    parts = []
    for rec in records:
        r_value, p_value = rec["r"], rec["p_surrogate"]
        text = rec["target"]
        if r_value is not None:
            text += f" ({r_value:+.4f}"
            if p_value is not None:
                text += f", p_surrogate={p_value:.4g}"
                if p_value < alpha:
                    text += ", nominal"
            text += ")"
        parts.append(text)
    return "; ".join(parts)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def bundle_provenance(path, data):
    path = Path(path)
    return {
        "path": str(path.resolve()), "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "metadata": data.get("_meta", {}) if isinstance(data, dict) else {},
    }


def plain_gene_target(target):
    """Map 'DRD2 (D2)' bundle labels to the direct CSV's 'DRD2' labels."""
    return str(target).split(" (", 1)[0].strip()


def profile_agreement(direct_rows, network_bundle, atlas, network, modality,
                      alpha=0.05):
    """Agreement/recovery for map and overlap profiles against network level.

    Among nominally significant direct map associations, recovery is the
    fraction also nominally significant with the same sign at network level.
    It is not an FDR-based recovery estimate.
    """
    network_rows = annotation_records(network_bundle, atlas, [network], modality,
                                      alpha=alpha, source="precomputed")
    indirect = {plain_gene_target(r["target"]) if modality == "genes" else r["target"]: r
                for r in network_rows}
    output = []
    for profile in ("map", "overlap"):
        direct = {r["target"]: r for r in direct_rows if r.get("profile") == profile}
        targets = sorted(set(direct) & set(indirect))
        pairs = [(finite_float(direct[t].get("r")), finite_float(indirect[t].get("r")))
                 for t in targets]
        pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
        correlation = None
        if len(pairs) >= 2:
            import numpy as np
            a = np.asarray([p[0] for p in pairs], float)
            b = np.asarray([p[1] for p in pairs], float)
            if np.std(a) > 0 and np.std(b) > 0:
                correlation = float(np.corrcoef(a, b)[0, 1])
        eligible = [t for t in targets
                    if finite_float(direct[t].get("p_surrogate", direct[t].get("p"))) is not None
                    and finite_float(direct[t].get("p_surrogate", direct[t].get("p"))) < alpha]
        recovered = [t for t in eligible
                     if finite_float(indirect[t].get("p_surrogate")) is not None
                     and indirect[t]["p_surrogate"] < alpha
                     and direct[t].get("r") * indirect[t].get("r") > 0]
        output.append({
            "atlas": atlas, "network": network, "modality": modality,
            "direct_profile": profile, "n_matched_targets": len(pairs),
            "profile_pearson_r": correlation,
            "n_direct_nominal": len(eligible), "n_recovered_same_sign": len(recovered),
            "recovery_same_sign": (len(recovered) / len(eligible)) if eligible else None,
            "recovered_targets": ";".join(recovered), "alpha": alpha,
            "recovery_definition": "nominal direct p<alpha AND nominal network p<alpha AND same sign",
        })
    return output


def write_dict_csv(path, rows, fieldnames=None):
    import csv
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(dict.fromkeys(k for row in rows for k in row))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)
