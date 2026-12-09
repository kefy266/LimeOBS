import sys
import unittest
from pathlib import Path

QT_DIR = Path(__file__).resolve().parents[1] / "limeobs_qt"
sys.path.insert(0, str(QT_DIR))

import exam_report


class ExamReportTest(unittest.TestCase):
    def test_answers_marks(self):
        # büyük harf doğru, küçük harf yanlış, boşluk boş
        out = exam_report.answers("BADX", "Bc d")
        self.assertEqual([a["state"] for a in out], ["d", "y", "b", "i"])
        self.assertEqual(out[1], {"n": 2, "key": "A", "mine": "C", "state": "y"})
        self.assertEqual(out[3]["key"], "–")

    def test_short_marks_are_blank(self):
        self.assertEqual([a["state"] for a in exam_report.answers("ABC", "A")], ["d", "b", "b"])

    def test_lesson_answers_counts_match(self):
        data = {"SC1": "BADACBABCD", "OC1": "BADaCB BCd"}
        out = exam_report.lesson_answers(data, 1, 10)
        self.assertEqual(sum(a["state"] == "d" for a in out), 7)
        self.assertEqual(sum(a["state"] == "y" for a in out), 2)
        self.assertEqual(exam_report.lesson_answers(data, 1, 20), [])  # soru sayısı tutmuyor
        self.assertEqual(exam_report.lesson_answers(data, 2, 10), [])

    def test_topics(self):
        sub = [{"lesson": "MATEMATİK", "konuAd": "RASYONEL SAYILAR", "SSay": 4, "Dog": 1, "Yan": 2, "Bas": 25},
               {"lesson": "TÜRKÇE", "konuAd": "X", "SSay": 0, "Dog": 0, "Yan": 0, "Bas": 0}, "bozuk"]
        out = exam_report.topics(sub, lambda s: {"MATEMATİK": "Matematik"}.get(s, s))
        self.assertEqual(out, [{"lesson": "Matematik", "name": "RASYONEL SAYILAR", "q": 4, "d": 1, "y": 2, "b": 1,
                                "rate": 25}])

    def test_paren_title(self):
        self.assertEqual(exam_report._fix_parens("Ana Düşünce (ana Fikir), Tablo -grafik (ilgi)"),
                         "Ana Düşünce (Ana Fikir), Tablo -Grafik (İlgi)")

    def test_summary(self):
        s = exam_report.summary({"O7": "66.74", "ogrSaySube": 23, "ogrSay": "179", "kitapcik": "AAAAAA"})
        self.assertEqual(s, {"avgNet": 66.74, "classSize": 23, "schoolSize": 179, "booklet": "A"})


if __name__ == "__main__":
    unittest.main()
