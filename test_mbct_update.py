"""Focused regression tests that do not require CBIG reference data or PyQt6."""
import json
import sys
import tempfile
import types
import unittest
from unittest import mock
from pathlib import Path

import numpy as np
import pandas as pd

from mbct_results import (annotation_records, bh_adjust, correspondence_records,
                          finite_float, profile_agreement, two_sided_surrogate_p)


class StatisticsTests(unittest.TestCase):
    def test_two_sided_surrogate_plus_one(self):
        self.assertEqual(two_sided_surrogate_p(0.5, [-0.6, 0.2, 0.5]), 3 / 4)
        self.assertIsNone(two_sided_surrogate_p(0.5, []))

    def test_bh_with_missing_is_monotone(self):
        q = bh_adjust([0.01, None, 0.02, 0.5])
        self.assertIsNone(q[1])
        np.testing.assert_allclose([q[0], q[2], q[3]], [0.03, 0.03, 0.5])
        self.assertLessEqual(q[0], q[2])
        self.assertLessEqual(q[2], q[3])

    def test_results_table_p_value_cleaning(self):
        p_values, networks = [0.01, None, float("nan")], list(range(5))
        clean = [finite_float(p_values[i]) if i < len(p_values) else None
                 for i in range(len(networks))]
        self.assertEqual(clean, [0.01, None, None, None, None])
        self.assertEqual(len(clean), len(networks))

    def test_missing_p_does_not_remove_network(self):
        rows = correspondence_records({
            "atlas_code": "X", "networks": ["A", "B"],
            "overlaps": [0.2, 0.1], "p_values": [None]})
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["p_nct_spin"] is None for row in rows))
        self.assertTrue(all(row["nominal_significant"] is None for row in rows))

    def test_cbig_parser_never_imputes(self):
        # nibabel is imported by the module but is not needed by this parser.
        sys.modules.setdefault("nibabel", types.ModuleType("nibabel"))
        from nct_application.cbig_analysis import CBIGNetworkCorrespondence
        frame = pd.DataFrame({"Dice": [0.2, 0.1], "p_value": [0.01, "bad"]})
        values, column = CBIGNetworkCorrespondence._extract_pvalues(frame, 2)
        self.assertEqual(column, "p_value")
        self.assertEqual(values[0], 0.01)
        self.assertIsNone(values[1])
        values, column = CBIGNetworkCorrespondence._extract_pvalues(frame[["Dice"]], 2)
        self.assertIsNone(column)
        self.assertEqual(values, [None, None])


class BundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parent
        cls.genes = json.loads((cls.root / "data/transcriptomics_mapping.json").read_text())

    def test_mirrored_bundles_are_identical(self):
        import hashlib
        def digest(path):
            return hashlib.sha256(path.read_bytes()).hexdigest()
        default = self.root / "data/transcriptomics_mapping.json"
        mirrored = self.root / "data/transcriptomics_mapping_mirror.json"
        self.assertEqual(digest(default), digest(mirrored))
        self.assertEqual(digest(mirrored),
                         "c567889b2f47af9926eeaf7cb880db16177da944179223453b9be271280c7e8b")

    def test_final_mirrored_nominal_counts(self):
        for atlas, expected in (("EG17", 14), ("TY17", 9)):
            rows = annotation_records(self.genes, atlas, list(self.genes[atlas]),
                                      "genes", input_name="test")
            self.assertEqual(len(rows), 153)
            self.assertEqual(sum(row["nominal_significant"] is True for row in rows), expected)
            self.assertTrue(all(row["n_surrogates"] == 1000 for row in rows))

    def test_structured_fdr_covers_selected_family(self):
        rows = annotation_records(self.genes, "EG17", ["Default", "LatVis"],
                                  "genes", input_name="test")
        self.assertEqual(len(rows), 18)
        self.assertTrue(all("q_bh_fdr" in row and "fdr_family" in row for row in rows))


class DirectAndCliTests(unittest.TestCase):
    def test_direct_defaults(self):
        from direct_map_annotation import build_parser
        args = build_parser().parse_args(["--input", "x.nii.gz"])
        self.assertEqual(args.lr_mirror, "bidirectional")
        self.assertEqual(args.n_perm, 1000)
        self.assertEqual(args.max_threshold, np.inf)

    def test_direct_fdr_is_computed_per_declared_profile_family(self):
        from direct_map_annotation import annotate
        profiles = {
            "map": np.array([1.0, 1.0, 0.0]),
            "overlap": np.array([1.0, 0.0, 0.0]),
        }
        targets = {"A": np.array([1.0, 2.0, 3.0]),
                   "B": np.array([1.0, 2.0, 4.0])}
        surrogates = {"A": {"p": 0.01}, "B": {"p": 0.02}}
        with mock.patch("direct_map_annotation.spin_p",
                        side_effect=lambda profile, r_obs, null: null["p"]):
            rows, _ = annotate(profiles, targets, surrogates, "pet", "fixture")
        for profile in profiles:
            family = [row for row in rows if row["profile"] == profile]
            self.assertEqual(len(family), 2)
            self.assertTrue(all(row["q_bh_fdr"] == 0.02 for row in family))
            self.assertTrue(all("profile=" + profile in row["fdr_family"]
                                for row in family))

    def test_surrogate_cache_reuse_and_content_key(self):
        from argparse import Namespace
        from direct_map_annotation import surrogate_cache
        class FakeBase:
            def __init__(self, x, D, seed):
                self.x = np.asarray(x)
            def __call__(self, n):
                return np.tile(self.x, (n, 1))
        with tempfile.TemporaryDirectory() as directory:
            args = Namespace(null_cache=directory, n_perm=3, seed=1234, cache_only=False)
            targets = {"A": np.array([1.0, 2.0, 3.0])}
            distances = np.zeros((3, 3))
            first, info1 = surrogate_cache("toy", targets, distances, args, FakeBase)
            args.cache_only = True
            second, info2 = surrogate_cache("toy", targets, distances, args, FakeBase)
            self.assertEqual(info1["status"], "generated")
            self.assertEqual(info2["status"], "reused")
            np.testing.assert_array_equal(first["A"], second["A"])
            with self.assertRaises(FileNotFoundError):
                surrogate_cache("toy", {"A": np.array([1.0, 2.0, 4.0])},
                                distances, args, FakeBase)

    def test_agreement_and_recovery_definition(self):
        bundle = {"X": {"N": [["A", 0.4, 0.01], ["B", -0.3, 0.2]]}}
        direct = [
            {"profile": "map", "target": "A", "r": 0.5, "p_surrogate": 0.01},
            {"profile": "map", "target": "B", "r": 0.2, "p_surrogate": 0.01},
        ]
        result = profile_agreement(direct, bundle, "X", "N", "pet")[0]
        self.assertEqual(result["n_direct_nominal"], 2)
        self.assertEqual(result["n_recovered_same_sign"], 1)
        self.assertEqual(result["recovery_same_sign"], 0.5)

    def test_structured_cli_export(self):
        import mbct_cli
        original = mbct_cli._analyze_one
        try:
            mbct_cli._analyze_one = lambda path, args: {
                "input": path, "status": "success", "atlas_dir": None,
                "result": {"status": "success", "atlas_code": "EG17",
                           "networks": ["Default", "LatVis"], "overlaps": [0.3, 0.2],
                           "p_values": [0.01, None], "overlap_metric": "Dice",
                           "brain_space": "FSLMNI2mm"}}
            with tempfile.TemporaryDirectory() as directory:
                args = mbct_cli.build_parser().parse_args([
                    "analyze", "--input", "x.nii.gz", "--atlas", "EG17", "--out", directory])
                # Input existence is checked before the mocked engine.
                input_path = Path(directory) / "x.nii.gz"
                input_path.write_bytes(b"test fixture")
                args.input = str(input_path)
                self.assertEqual(mbct_cli.cmd_analyze(args), 0)
                corr = pd.read_csv(Path(directory) / "correspondence.csv")
                ann = pd.read_csv(Path(directory) / "network_annotations.csv")
                provenance = json.loads((Path(directory) / "provenance.json").read_text())
                self.assertEqual(len(corr), 2)
                self.assertTrue(pd.isna(corr.loc[1, "p_nct_spin"]))
                self.assertGreater(len(ann), 0)
                self.assertIn("sha256", provenance["annotation_bundles"]["transcriptomics"])
        finally:
            mbct_cli._analyze_one = original


if __name__ == "__main__":
    unittest.main()
