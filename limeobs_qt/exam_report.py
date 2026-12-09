"""
Deneme sınavı karnesinin (examDashboard.php → getSchoolReport) ayrıntıları: cevap anahtarı, işaretlemeler, konu analizi.

Karnedeki alanlar (ders sırası i = 1..6: Türkçe, Matematik, Din Kültürü, Fen, Sosyal/İnkılap, İngilizce; 7 = toplam):
  SR{i} soru sayısı, D{i}/Y{i} doğru/yanlış, N{i} net, O{i} karşılaştırma ortalamasının neti, BO{i} başarı yüzdesi
  SC{i} cevap anahtarı (kitapçığa göre), OC{i} öğrencinin işaretlemesi: büyük harf doğru, küçük harf yanlış, boşluk boş
  ogrSaySube / ogrSay: sınıftaki / okuldaki öğrenci sayısı, kitapcik: ders ders kitapçık türleri
subanal: [{lesson, konuAd, SSay, Dog, Yan, Bas}] konu bazında soru, doğru, yanlış ve başarı yüzdesi
"""

import re

LESSON_COUNT = 6
_CHOICES = set("ABCDE")


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def answers(key: str, marked: str):
    """Ders cevaplarını soru soru döner: [{n, key, mine, state}] (state: d doğru, y yanlış, b boş, i iptal)."""
    key = key or ""
    marked = (marked or "").ljust(len(key))
    out = []
    for n, (k, m) in enumerate(zip(key, marked), start=1):
        k = k.upper()
        if k not in _CHOICES:
            state, mine = "i", m.strip().upper()
        elif not m.strip() or m in "-*":
            state, mine = "b", ""
        elif m.isupper() and m == k:
            state, mine = "d", m
        else:
            state, mine = "y", m.upper()
        out.append({"n": n, "key": k if k in _CHOICES else "–", "mine": mine, "state": state})
    return out


def lesson_answers(data: dict, i: int, question_count):
    """i. dersin soru soru sonucu; anahtar yoksa ya da soru sayısı tutmuyorsa boş liste."""
    key, marked = data.get(f"SC{i}") or "", data.get(f"OC{i}") or ""
    if not key or (question_count and len(key) != int(question_count)):
        return []
    return answers(key, marked)


def _fix_parens(s: str) -> str:
    """'(ana Fikir)' → '(Ana Fikir)'"""
    return re.sub(r"([(/-])(\w)", lambda m: m.group(1) + {"i": "İ", "ı": "I"}.get(m.group(2), m.group(2).upper()), s)


def topics(subanal, lesson_name=lambda s: s, title=lambda s: s):
    """Konu analizi: [{lesson, name, q, d, y, b, rate}] (karnedeki sırayla)."""
    out = []
    for t in subanal or []:
        if not isinstance(t, dict):
            continue
        q = int(_num(t.get("SSay")) or 0)
        if q <= 0:
            continue
        d, y = int(_num(t.get("Dog")) or 0), int(_num(t.get("Yan")) or 0)
        rate = _num(t.get("Bas"))
        out.append({
            "lesson": lesson_name(t.get("lesson") or ""), "name": _fix_parens(title((t.get("konuAd") or "").strip())),
            "q": q, "d": d, "y": y, "b": max(0, q - d - y), "rate": round(rate if rate is not None else d * 100 / q),
        })
    return out


def summary(data: dict):
    """Karnenin genel bilgileri."""
    def count(k):
        v = _num(data.get(k))
        return int(v) if v else 0
    return {
        "avgNet": round(_num(data.get(f"O{LESSON_COUNT + 1}")) or 0, 2),
        "classSize": count("ogrSaySube"),
        "schoolSize": count("ogrSay"),
        "booklet": (data.get("kitapcik") or "").strip()[:1],
    }
