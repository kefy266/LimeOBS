import sys
import unittest
from pathlib import Path

QT_DIR = Path(__file__).resolve().parents[1] / "limeobs_qt"
sys.path.insert(0, str(QT_DIR))

from platform_paths import data_dir, update_cache_dir


class PlatformPathTests(unittest.TestCase):
    def test_source_uses_project_directory(self):
        self.assertEqual(data_dir("/project", frozen=False), Path("/project"))

    def test_windows_uses_roaming_appdata(self):
        env = {"APPDATA": r"C:\Users\Test\AppData\Roaming"}
        self.assertEqual(
            data_dir("/bundle", frozen=True, platform="win32", environ=env, home="/home/test"),
            Path(env["APPDATA"]) / "LimeOBS",
        )

    def test_linux_honours_xdg_directories(self):
        env = {"XDG_CONFIG_HOME": "/disk/config", "XDG_CACHE_HOME": "/disk/cache"}
        self.assertEqual(
            data_dir("/bundle", frozen=True, platform="linux", environ=env, home="/home/test"),
            Path("/disk/config/limeobs"),
        )
        self.assertEqual(
            update_cache_dir(platform="linux", environ=env, home="/home/test"),
            Path("/disk/cache/limeobs/updates"),
        )

    def test_unsupported_platform_fails_clearly(self):
        with self.assertRaisesRegex(RuntimeError, "Windows ve Linux"):
            data_dir("/bundle", frozen=True, platform="darwin", environ={}, home="/home/test")


if __name__ == "__main__":
    unittest.main()
