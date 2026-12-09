"""Core desktop extraction tests; numerical regression remains in test_mbct_update."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import unittest
import tempfile
from pathlib import Path
from unittest import mock
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
import theme_manager as tm
from mbct_core_app import CoreMainWindow


class CoreApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def test_core_window_has_only_core_tabs_and_live_theme(self):
        tm.apply_theme(self.app, "win11")
        window = CoreMainWindow(); window.show(); QTest.qWait(30)
        try:
            labels = [window.tabs.tabText(i) for i in range(window.tabs.count())]
            self.assertEqual(len(labels), 4)
            self.assertTrue(any("Home" in x for x in labels))
            self.assertTrue(any("Analysis" in x for x in labels))
            self.assertTrue(any("Results" in x for x in labels))
            self.assertTrue(any("Help" in x for x in labels))
            self.assertFalse(hasattr(window, "brain_viewer_tab"))
            window._toggle_theme(); self.assertEqual(tm.CURRENT, "dark")
            window._toggle_theme(); self.assertEqual(tm.CURRENT, "win11")
        finally:
            window.close(); window.deleteLater()
            # Process every delayed Home-animation slot after label destruction.
            QTest.qWait(1600)

    def test_results_scan_includes_per_user_mni_templates(self):
        window = CoreMainWindow()
        try:
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                user_dir = root / "user"
                resource_dir = root / "packaged"
                templates = user_dir / "mni_templates"
                templates.mkdir(parents=True)
                fixture = templates / "mni_icbm152_test.nii.gz"
                fixture.write_bytes(b"template discovery fixture")
                with mock.patch("paths.user_data_dir", return_value=user_dir), \
                     mock.patch("mbct_core_app._resource_dir", return_value=resource_dir):
                    window.results_tab.template_paths.clear()
                    window.results_tab._scan_templates()
                self.assertEqual(window.results_tab.template_paths.get(fixture.name),
                                 str(fixture))
        finally:
            window.close(); window.deleteLater(); QTest.qWait(20)

    def test_no_retired_entrypoint_or_edition_switch(self):
        source = (Path(__file__).parent/"mbct_core_app.py").read_text(encoding="utf-8")
        self.assertNotIn("nct_desktop_app_IMPROVED", source)
        self.assertNotIn("MBCT_EDITION", source)


if __name__ == "__main__": unittest.main()
