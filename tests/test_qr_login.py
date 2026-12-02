import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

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
        self.assertEqual(len(session.metin.partition("#")[2].split(".")), 6)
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

    def test_device_record_round_trip(self):
        session = qr_login.QrOturumu("https://lime.example")
        with tempfile.TemporaryDirectory() as directory:
            qr_login.kaydi_yaz(directory, session.cihaz_kaydi)
            self.assertEqual(qr_login.kaydi_oku(directory), session.cihaz_kaydi)
            qr_login.kaydi_sil(directory)
            self.assertIsNone(qr_login.kaydi_oku(directory))

    @patch("qr_login.requests.get")
    def test_remote_revoke_status(self, get):
        response = Mock()
        response.status_code = 200
        response.json.return_value = {"revoked": True}
        get.return_value = response
        record = {"sunucu": "https://lime.example", "id": "device", "anahtar": "secret", "ad": "PC"}

        self.assertTrue(qr_login.cihaz_durumu(record))
        get.assert_called_once_with(
            "https://lime.example/v1/device/device",
            headers={"X-Device-Secret": "secret"},
            timeout=10,
        )

    @patch("qr_login.requests.put")
    def test_device_registration_uses_secret_header(self, put):
        put.return_value = Mock()
        session = qr_login.QrOturumu("https://lime.example")

        session.cihazi_kaydet()

        self.assertEqual(
            put.call_args.kwargs["headers"]["X-Device-Secret"],
            session.cihaz_anahtari,
        )
        put.return_value.raise_for_status.assert_called_once()

    @patch("qr_login.requests.delete")
    def test_local_logout_closes_mobile_record(self, delete):
        response = Mock(status_code=200)
        delete.return_value = response
        record = {"sunucu": "https://lime.example", "id": "device", "anahtar": "secret", "ad": "PC"}

        qr_login.cihazi_kapat(record)

        delete.assert_called_once_with(
            "https://lime.example/v1/device/device",
            headers={"X-Device-Secret": "secret"},
            timeout=10,
        )
        response.raise_for_status.assert_called_once()


if __name__ == "__main__":
    unittest.main()
