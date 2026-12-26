import os
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from axiom_calculator import AxiomCalculator
from axiom_state import is_directory_writable, portable_data_dir


class StorageFallbackTests(unittest.TestCase):
    def test_writable_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertTrue(is_directory_writable(Path(directory) / "new" / "folder"))
            blocker = Path(directory) / "not-a-folder"
            blocker.write_text("x", encoding="utf-8")
            self.assertFalse(is_directory_writable(blocker))
            self.assertFalse(is_directory_writable(blocker / "child"))

    def test_portable_data_dir(self):
        self.assertEqual(portable_data_dir().name, "data")

    def test_blocked_default_uses_portable_folder_and_saves(self):
        with tempfile.TemporaryDirectory() as directory:
            root_path = Path(directory)
            blocker = root_path / "blocked"
            blocker.write_text("this is a file, not a folder", encoding="utf-8")
            fallback = root_path / "portable"
            root = tk.Tk()
            root.withdraw()
            try:
                with patch.dict(os.environ, {"AXIOM_CALC_DATA_DIR": ""}), \
                        patch("axiom_calculator.resolve_data_dir", return_value=blocker), \
                        patch("axiom_calculator.portable_data_dir", return_value=fallback):
                    app = AxiomCalculator(root)
                self.assertTrue(app.using_fallback_data_dir)
                self.assertEqual(app.data_dir, fallback)
                app._save()
                self.assertTrue((fallback / "state.json").exists())
            finally:
                root.destroy()

    def test_explicit_data_folder_is_not_redirected(self):
        with tempfile.TemporaryDirectory() as directory:
            root_path = Path(directory)
            blocker = root_path / "blocked"
            blocker.write_text("this is a file, not a folder", encoding="utf-8")
            root = tk.Tk()
            root.withdraw()
            try:
                with patch("axiom_calculator.portable_data_dir", return_value=root_path / "should-not-use"):
                    app = AxiomCalculator(root, data_dir=str(blocker))
                self.assertFalse(app.using_fallback_data_dir)
                self.assertEqual(app.data_dir, blocker.resolve())
                self.assertFalse((root_path / "should-not-use").exists())
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main()
