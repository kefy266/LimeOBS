import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

import akbim_api


class SessionStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cookie_file = Path(self.temp_dir.name) / "session.json"
        self.original_cookies = akbim_api.session.cookies
        akbim_api.session.cookies = requests.cookies.RequestsCookieJar()

    def tearDown(self):
        akbim_api.session.cookies = self.original_cookies
        self.temp_dir.cleanup()

    def test_round_trip_preserves_cookie_properties(self):
        cookie = requests.cookies.create_cookie(
            name="PHPSESSID",
            value="secret-session",
            domain="school.example",
            path="/obs",
            secure=True,
            expires=2_000_000_000,
            rest={"HttpOnly": None, "SameSite": "Lax"},
        )
        akbim_api.session.cookies.set_cookie(cookie)

        with patch.object(akbim_api, "COOKIE_FILE", str(self.cookie_file)):
            akbim_api.save_session()
            akbim_api.session.cookies.clear()
            self.assertTrue(akbim_api.load_session())

        loaded = next(iter(akbim_api.session.cookies))
        self.assertEqual(loaded.name, "PHPSESSID")
        self.assertEqual(loaded.value, "secret-session")
        self.assertEqual(loaded.domain, "school.example")
        self.assertEqual(loaded.path, "/obs")
        self.assertTrue(loaded.secure)
        self.assertEqual(loaded.expires, 2_000_000_000)
        self.assertTrue(loaded.has_nonstandard_attr("HttpOnly"))

    def test_saved_file_is_json_and_private(self):
        akbim_api.session.cookies.set("name", "value")
        with patch.object(akbim_api, "COOKIE_FILE", str(self.cookie_file)):
            akbim_api.save_session()

        payload = json.loads(self.cookie_file.read_text(encoding="utf-8"))
        self.assertEqual(payload["version"], 1)
        self.assertEqual(payload["cookies"][0]["name"], "name")
        if os.name == "posix":
            self.assertEqual(self.cookie_file.stat().st_mode & 0o777, 0o600)

    def test_invalid_file_does_not_replace_current_session(self):
        akbim_api.session.cookies.set("existing", "keep")
        self.cookie_file.write_text("not json", encoding="utf-8")

        with patch.object(akbim_api, "COOKIE_FILE", str(self.cookie_file)):
            self.assertFalse(akbim_api.load_session())

        self.assertEqual(akbim_api.session.cookies.get("existing"), "keep")

    def test_rejects_legacy_pickle_without_deserializing_it(self):
        self.cookie_file.write_bytes(b"\x80\x04cos\nsystem\n.")

        with patch.object(akbim_api, "COOKIE_FILE", str(self.cookie_file)):
            self.assertFalse(akbim_api.load_session())


if __name__ == "__main__":
    unittest.main()
