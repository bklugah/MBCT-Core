"""Verify hash-locked shared infrastructure and retired-monolith removal."""
import hashlib
import json
from pathlib import Path
import unittest


class SharedInfrastructureTests(unittest.TestCase):
    def test_shared_files_match_canonical_release(self):
        root = Path(__file__).resolve().parent
        manifest = json.loads((root/"shared_manifest.json").read_text())
        self.assertEqual(manifest["schema"], "mbct-shared-ui-manifest/1")
        self.assertTrue(manifest["version"])
        for name, expected in manifest["files"].items():
            path = root/name
            self.assertTrue(path.is_file(), name)
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(actual, expected, f"Divergent shared file: {name}")

    def test_retired_full_application_is_not_shipped(self):
        root = Path(__file__).resolve().parent
        self.assertFalse((root/"nct_desktop_app_IMPROVED.py").exists())
        self.assertFalse((root/"utilities_tab.py").exists())


if __name__ == "__main__": unittest.main()
