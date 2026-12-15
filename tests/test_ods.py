import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "limeobs_qt"), str(ROOT / "akbim_frontend")]

import ods

# okul.ozdebir.net loadExamResult yanıtının biçimi (değerler örnek)
RESULT = {
    "nameSurname": "ÖRNEK ÖĞRENCİ",
    "lessons": [{"lesson": "TÜRKÇE"}, {"lesson": "MATEMATİK"}],
    "ss": [4, 3], "d": [2, 3], "y": [1, 0], "n": [1.67, 3],
    "examKey": ["ABCD", "BAD"], "answer": ["ABDD".replace("D", " ", 1)[:2] + "AD", "BAD"],
    "p": [{"label": "Puan", "puan": "418.582"}],
    "dereceLabel": ["Genel", "İl", "İlçe", "Kurum", "Şube"],
    "derece": [[17955, 709, 425, 136, 21]],
    "sayi": [{"label": "Türkiye Geneli", "value": 35952}, {"label": "İl", "value": 1204},
             {"label": "İlçe", "value": 691}, {"label": "Kurum", "value": 180}],
}


class OdsTest(unittest.TestCase):
    def test_answers(self):
        out = ods.answers("ABCDX", "AC D ")
        self.assertEqual([a["state"] for a in out], ["d", "y", "b", "d", "i"])
        self.assertEqual(out[1]["mine"], "C")

    def test_parse_result(self):
        r = ods.parse_result(RESULT, str.lower)
        self.assertEqual(r["point"], 418.58)
        tr = r["lessons"][0]
        self.assertEqual((tr["name"], tr["q"], tr["d"], tr["y"], tr["b"], tr["net"]), ("türkçe", 4, 2, 1, 1, 1.67))
        self.assertEqual(len(tr["answers"]), 4)
        self.assertEqual(r["ranks"][0], {"label": "Türkiye", "rank": 17955, "of": 35952})
        self.assertEqual(r["ranks"][3], {"label": "Kurum", "rank": 136, "of": 180})
        self.assertEqual(r["ranks"][4], {"label": "Şube", "rank": 21, "of": 0})

    def test_clean_url(self):
        self.assertEqual(ods.clean_url("okul.ozdebir.net/student/login.php"), "https://okul.ozdebir.net")
        self.assertEqual(ods.clean_url(""), ods.DEFAULT_URL)

    def test_link_saves_encrypted_number_and_relogins(self):
        with tempfile.TemporaryDirectory() as d:
            o = ods.Ods(d)
            ok = Mock(status_code=200, json=lambda: {"success": True})
            o.session.post = Mock(return_value=ok)
            o.link("okul.ozdebir.net", "06", "0601", "OKUL", "7", "12345")
            text = (Path(d) / "ods.json").read_text()
            self.assertNotIn("12345", text)
            self.assertEqual(ods.Ods(d)._number(), "12345")
            # oturum düşmüşse (yönlendirme) bir kez yeniden girip tekrar dener
            o.session.get = Mock(side_effect=[Mock(status_code=302), Mock(status_code=200, json=lambda: {
                "success": True, "kurumData": {"IlAd": "ANKARA", "KurumAd": " OKUL "},
                "examData": [{"id": 9, "SinavAd": "GİS-1", "Tarih": "2026-10-23 00:00:00", "DonemAd": "X"}]})])
            idx = o.index()
            self.assertEqual(o.session.post.call_count, 2)
            self.assertEqual(idx["exams"][0]["date"].isoformat(), "2026-10-23")
            o.unlink()
            self.assertFalse((Path(d) / "ods.json").exists())

    def test_standalone_flag_persists_and_clears(self):
        with tempfile.TemporaryDirectory() as d:
            o = ods.Ods(d)
            self.assertFalse(o.standalone)
            o.remember(standalone=True)  # bağlı değilken yazılmaz
            self.assertFalse((Path(d) / "ods.json").exists())
            o.session.post = Mock(return_value=Mock(status_code=200, json=lambda: {"success": True}))
            o.link("okul.ozdebir.net", "06", "0601", "OKUL", "7", "12345")
            o.remember(standalone=True, name="Ali Veli")
            again = ods.Ods(d)
            self.assertTrue(again.standalone)
            self.assertEqual(again.config["name"], "Ali Veli")
            again.remember(standalone=False)  # OBS girişi yapılınca ODS o hesaba bağlanır
            self.assertFalse(ods.Ods(d).standalone)
            self.assertTrue(ods.Ods(d).linked)

    def test_rejected_login(self):
        with tempfile.TemporaryDirectory() as d:
            o = ods.Ods(d)
            o.session.post = Mock(return_value=Mock(status_code=200, json=lambda: {"success": False, "error": "Yok"}))
            with self.assertRaises(ods.OdsError):
                o.link("x", "06", "1", "K", "7", "1")
            self.assertFalse(o.linked)


if __name__ == "__main__":
    unittest.main()
