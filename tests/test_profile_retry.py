import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "limeobs_qt"), str(ROOT / "akbim_frontend")]

from PySide6.QtCore import QCoreApplication

import api_bridge
import backend

EMPTY = {"role": "Öğrenci", "student_name": None, "raw_fields": {}}
FULL = {"role": "Öğrenci", "student_name": "DENİZ YILMAZ", "raw_fields": {}}


class ProfileRetryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.b = backend.Backend(self.dir.name)
        self.b._logged_in = True

    def load(self, *answers):
        with patch.object(api_bridge, "get_adaptive_profile_data", side_effect=answers), \
                patch.object(api_bridge, "get_school_metadata", return_value={}), \
                patch.object(api_bridge, "check_session_status", return_value=False), \
                patch.object(api_bridge, "ensure_valid_session", return_value=True) as login:
            return self.b._load_profile(), login

    def test_second_try_after_session_refresh(self):
        result, login = self.load(EMPTY, FULL)
        self.assertEqual(result["name"], "Deniz Yılmaz")
        login.assert_called_once()

    def test_missing_name_is_an_error_not_a_placeholder(self):
        with self.assertRaises(RuntimeError):
            self.load(EMPTY, EMPTY)

    def test_failure_schedules_limited_retries_and_recovers(self):
        with patch.object(backend.QTimer, "singleShot") as later, patch.object(self.b, "refresh") as refresh:
            for _ in range(10):
                self.b._on_result("profile", {"error": "x"})
            self.assertEqual(later.call_count, len(backend.PROFILE_RETRY_S))
            self.assertEqual(self.b.profile, {})
            self.b._on_result("home", {"title": "Merhaba"})
            self.b._on_result("profile", {"name": "Deniz Yılmaz"})
            self.assertEqual(self.b.page("home")["title"], "Merhaba Deniz")
            refresh.assert_called_once_with("home")


if __name__ == "__main__":
    unittest.main()
