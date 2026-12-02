import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.exceptions import InvalidTag

QT_DIR = Path(__file__).resolve().parents[1] / "limeobs_qt"
sys.path.insert(0, str(QT_DIR))

import qr_login


class QrLoginTests(unittest.TestCase):
    def test_phone_payload_round_trip(self):
        session = qr_login.QrOturumu("https://lime.example/")
        identity, encrypted = qr_login.telefon_gibi_sifrele(
            session.metin, "okul.example", "12345678901", "çok-gizli"
        )

        self.assertEqual(identity, session.kimlik)
        self.assertEqual(
            session.coz(encrypted),
            {
                "okul": "okul.example",
                "tc": "12345678901",
                "sifre": "çok-gizli",
                "t": unittest.mock.ANY,
            },
        )

    def test_rejects_expired_payload(self):
        session = qr_login.QrOturumu("https://lime.example")
        with patch.object(time, "time", return_value=1_000):
            _, encrypted = qr_login.telefon_gibi_sifrele(
                session.metin, "okul.example", "12345678901", "secret"
            )
        with patch.object(time, "time", return_value=1_000 + qr_login.SURE_SN + 1):
            with self.assertRaisesRegex(ValueError, "süresi dolmuş"):
                session.coz(encrypted)

    def test_tampered_payload_is_rejected(self):
        session = qr_login.QrOturumu("https://lime.example")
        _, encrypted = qr_login.telefon_gibi_sifrele(
            session.metin, "okul.example", "12345678901", "secret"
        )
        tampered = bytearray(qr_login._b64u_coz(encrypted))
        tampered[-1] ^= 1
        with self.assertRaises(InvalidTag):
            session.coz(qr_login._b64u(bytes(tampered)))


if __name__ == "__main__":
    unittest.main()
