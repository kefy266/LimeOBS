import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

QT_DIR = Path(__file__).resolve().parents[1] / "limeobs_qt"
sys.path.insert(0, str(QT_DIR))

import updater


class UpdaterTests(unittest.TestCase):
    def test_assets_are_limited_to_windows_and_linux_appimage(self):
        with patch.object(updater.sys, "platform", "win32"):
            self.assertEqual(updater._asset_name(), "LimeOBS-Windows-Portable.zip")
        with patch.object(updater.sys, "platform", "linux"), patch.dict(
            updater.os.environ, {"APPIMAGE": "/apps/LimeOBS.AppImage"}, clear=True
        ):
            self.assertEqual(updater._asset_name(), "LimeOBS-x86_64.AppImage")
        with patch.object(updater.sys, "platform", "darwin"):
            self.assertIsNone(updater._asset_name())

    def test_windows_archive_extracts_expected_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "update.zip"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("LimeOBS/LimeOBS.exe", b"exe")
                package.writestr("LimeOBS/_internal/library.dll", b"dll")

            executable = updater._extract_windows_update(archive, root / "out")

            self.assertEqual(executable.read_bytes(), b"exe")

    def test_windows_archive_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "update.zip"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("../outside.txt", b"unsafe")
                package.writestr("LimeOBS/LimeOBS.exe", b"exe")

            with self.assertRaisesRegex(ValueError, "güvensiz"):
                updater._extract_windows_update(archive, root / "out")
            self.assertFalse((root / "outside.txt").exists())

    def test_windows_archive_rejects_drive_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "update.zip"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("C:/Windows/unsafe.txt", b"unsafe")
                package.writestr("LimeOBS/LimeOBS.exe", b"exe")

            with self.assertRaisesRegex(ValueError, "güvensiz"):
                updater._extract_windows_update(archive, root / "out")

    def test_windows_archive_requires_executable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "update.zip"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("README.txt", "missing")

            with self.assertRaisesRegex(ValueError, "LimeOBS.exe"):
                updater._extract_windows_update(archive, root / "out")


if __name__ == "__main__":
    unittest.main()
