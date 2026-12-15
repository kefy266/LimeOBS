"""
Akbim ODS (Online Değerlendirme Sistemi) bağlantısı: yayınevi/kurum deneme sınavlarının sonuçları.
Akbim OBS'ten ayrı bir üründür (ör. https://okul.ozdebir.net). Şifre yoktur; il → kurum → sınıf seviyesi →
öğrenci no / T.C. ile girilir.

  GET  /backend/city                              → [{Plaka, Ad}]
  GET  /backend/city?action=loadKurum&City=<plaka> → [{KurumAd, KurumKod, KurumId}]
  POST /backend/login.php  logintype=5, city, kurum, classLevel, tcno → {success, error}
  GET  /student/webStuActions.php?action=loadIndex  → {success, kurumData{IlAd, KurumAd}, examData[{id, SinavKod,
       SinavAd, Tarih, Donem, DonemAd}]}
  GET  /student/webStuActions.php?action=loadExamResult&examId=<id> → {success, msg, data{nameSurname,
       lessons[{lesson, group?}], ss[], d[], y[], n[], examKey[], answer[], p[{label, puan}], dereceLabel[],
       derece[[...]], sayi[{label, value}]}}

Bağlantı bilgileri veri dizininde ods.json'da tutulur; öğrenci no / T.C. cihaz anahtarıyla şifrelidir.
"""
import json
from datetime import datetime
from pathlib import Path

import requests

try:
    import security
except ImportError:  # pragma: no cover
    from akbim_frontend import security

DEFAULT_URL = "https://okul.ozdebir.net"
CONFIG_NAME = "ods.json"
LEVELS = [str(n) for n in range(4, 13)]
_CHOICES = set("ABCDE")
_UA = "Mozilla/5.0 (X11; Linux x86_64) LimeOBS"


class OdsError(Exception):
    pass


def clean_url(url: str) -> str:
    url = (url or DEFAULT_URL).strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    # Kullanıcı giriş sayfasının adresini yapıştırmış olabilir
    for tail in ("/student/login.php", "/student/main.php", "/student", "/index.php"):
        if url.endswith(tail):
            url = url[: -len(tail)]
    return url


def answers(key: str, marked: str):
    """ODS işaretlemesi düz harftir: anahtarla aynıysa doğru, boşluksa boş, başka harfse yanlış."""
    key = key or ""
    marked = (marked or "").ljust(len(key))
    out = []
    for n, (k, m) in enumerate(zip(key, marked), start=1):
        k, m = k.upper(), m.strip().upper()
        if k not in _CHOICES:
            state = "i"
        elif not m or m in "-*":
            state, m = "b", ""
        elif m == k:
            state = "d"
        else:
            state = "y"
        out.append({"n": n, "key": k if k in _CHOICES else "–", "mine": m, "state": state})
    return out


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0


def parse_result(data: dict, lesson_name=lambda s: s):
    """loadExamResult verisini LimeOBS sınav kaydının ders/puan/derece alanlarına çevirir."""
    ss, d, y, n = (data.get(k) or [] for k in ("ss", "d", "y", "n"))
    keys, marks = data.get("examKey") or [], data.get("answer") or []
    lessons = []
    for i, lesson in enumerate(data.get("lessons") or []):
        q = int(_num(ss[i] if i < len(ss) else 0))
        dg = int(_num(d[i] if i < len(d) else 0))
        yn = int(_num(y[i] if i < len(y) else 0))
        key = keys[i] if i < len(keys) else ""
        lessons.append({
            "name": lesson_name((lesson or {}).get("lesson") or ""), "group": (lesson or {}).get("group") or "",
            "q": q, "d": dg, "y": yn, "b": max(0, q - dg - yn), "net": round(_num(n[i] if i < len(n) else 0), 2),
            "avg": 0, "answers": answers(key, marks[i] if i < len(marks) else "") if key and len(key) == q else [],
        })
    points = data.get("p") or []
    labels = data.get("dereceLabel") or []
    ranks_row = (data.get("derece") or [[]])[0] if data.get("derece") else []
    counts = {}
    for item in data.get("sayi") or []:
        label = (item.get("label") or "").lower()
        key = "Genel" if "genel" in label or "türkiye" in label else (item.get("label") or "").strip()
        counts[key] = int(_num(item.get("value")))
    ranks = []
    for i, label in enumerate(labels):
        if i < len(ranks_row) and ranks_row[i]:
            ranks.append({"label": "Türkiye" if label == "Genel" else label, "rank": int(_num(ranks_row[i])),
                          "of": counts.get(label, 0)})
    return {
        "lessons": lessons,
        "point": round(_num(points[0].get("puan")), 2) if points else 0,
        "points": [{"label": p.get("label") or "", "value": round(_num(p.get("puan")), 2)} for p in points],
        "ranks": ranks,
    }


class Ods:
    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self.session = requests.Session()
        self.session.headers["User-Agent"] = _UA
        self.config = self._read_config()
        self.url = clean_url(self.config.get("url") or DEFAULT_URL)
        self._load_cookies()

    # ---------------------------------------------------------------- kayıt

    @property
    def _config_path(self):
        return self.data_dir / CONFIG_NAME

    def _read_config(self):
        try:
            cfg = json.loads(self._config_path.read_text(encoding="utf-8"))
            return cfg if isinstance(cfg, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write_config(self):
        path = self._config_path
        tmp = path.with_name(f".{path.name}.tmp")
        tmp.write_text(json.dumps(self.config, ensure_ascii=False, indent=1), encoding="utf-8")
        try:
            tmp.chmod(0o600)
        except OSError:
            pass
        tmp.replace(path)

    def _load_cookies(self):
        for c in self.config.get("cookies") or []:
            if isinstance(c, dict) and c.get("name") and isinstance(c.get("value"), str):
                self.session.cookies.set(c["name"], c["value"], domain=c.get("domain") or "", path=c.get("path") or "/")

    def _save_cookies(self):
        self.config["cookies"] = [{"name": c.name, "value": c.value, "domain": c.domain, "path": c.path}
                                  for c in self.session.cookies]
        self._write_config()

    @property
    def linked(self) -> bool:
        return bool(self.config.get("number"))

    @property
    def standalone(self) -> bool:
        """OBS hesabı olmadan, yalnızca ODS ile giriş yapılmış mı (uygulama yalnız ODS sınavlarını gösterir)."""
        return self.linked and bool(self.config.get("standalone"))

    def remember(self, **values):
        """Bağlantı kaydına ek bilgi yazar (ör. standalone, öğrenci adı)."""
        if not self.linked:
            return
        self.config.update(values)
        self._write_config()

    def _number(self):
        try:
            return security.decrypt_string(self.config.get("number") or "")
        except Exception:
            return ""

    def unlink(self):
        try:
            self.session.post(f"{self.url}/student/webStuActions.php", data={"action": "logout"}, timeout=8)
        except requests.RequestException:
            pass
        self.config = {}
        self.session.cookies.clear()
        try:
            self._config_path.unlink()
        except FileNotFoundError:
            pass

    # ---------------------------------------------------------------- kayıtsız (herkese açık) uçlar

    def cities(self, url=None):
        r = self.session.get(f"{clean_url(url or self.url)}/backend/city", timeout=10)
        r.raise_for_status()
        return [{"value": c.get("Plaka"), "label": (c.get("Ad") or "").strip()} for c in r.json() if c.get("Plaka")]

    def institutions(self, city, url=None):
        r = self.session.get(f"{clean_url(url or self.url)}/backend/city",
                             params={"action": "loadKurum", "City": city}, timeout=15)
        r.raise_for_status()
        return [{"value": k.get("KurumKod"), "label": " ".join((k.get("KurumAd") or "").split())}
                for k in r.json() if k.get("KurumKod")]

    # ---------------------------------------------------------------- giriş

    def _login(self, url, city, kurum, level, number):
        r = self.session.post(f"{url}/backend/login.php", timeout=15, data={
            "logintype": 5, "city": city, "kurum": kurum, "classLevel": level, "tcno": number})
        r.raise_for_status()
        try:
            res = r.json()
        except ValueError:
            raise OdsError("ODS sunucusu beklenmeyen bir yanıt verdi.")
        if not res.get("success"):
            raise OdsError(res.get("error") or res.get("msg") or "Bilgiler eşleşmedi. İl, kurum, seviye ve numarayı kontrol et.")

    def link(self, url, city, kurum, kurum_name, level, number):
        """Girişi dener; başarılıysa bilgileri (numara şifreli) kaydeder."""
        url = clean_url(url)
        number = (number or "").strip()
        if not (city and kurum and level and number):
            raise OdsError("İl, kurum, sınıf seviyesi ve numara gerekli.")
        self.session.cookies.clear()
        self._login(url, city, kurum, level, number)
        self.url = url
        self.config = {"url": url, "city": city, "kurum": kurum, "kurumName": kurum_name, "level": level,
                       "number": security.encrypt_string(number)}
        self._save_cookies()

    def _get(self, params, retry=True):
        r = self.session.get(f"{self.url}/student/webStuActions.php", params=params, timeout=20,
                             allow_redirects=False)
        res = None
        if r.status_code == 200:
            try:
                res = r.json()
            except ValueError:
                res = None
        if res is None or (res.get("success") is False and "oturum" in (res.get("msg") or "").lower()):
            if not retry or not self.linked:
                raise OdsError("ODS oturumu açılamadı.")
            c = self.config
            self._login(self.url, c.get("city"), c.get("kurum"), c.get("level"), self._number())
            self._save_cookies()
            return self._get(params, retry=False)
        return res

    # ---------------------------------------------------------------- veriler

    def index(self):
        res = self._get({"action": "loadIndex"})
        if not res.get("success"):
            raise OdsError(res.get("msg") or "ODS sınav listesi alınamadı.")
        k = res.get("kurumData") or {}
        exams = []
        for e in res.get("examData") or []:
            try:
                d = datetime.strptime((e.get("Tarih") or "")[:10], "%Y-%m-%d").date()
            except ValueError:
                d = None
            exams.append({"id": e.get("id"), "code": e.get("SinavKod") or "", "name": (e.get("SinavAd") or "").strip(),
                          "date": d, "period": (e.get("DonemAd") or "").strip()})
        return {"city": (k.get("IlAd") or "").strip(), "school": " ".join((k.get("KurumAd") or "").split()),
                "exams": exams}

    def result(self, exam_id):
        res = self._get({"action": "loadExamResult", "examId": exam_id})
        if not res.get("success"):
            return None  # sonuç henüz yayınlanmamış
        return res.get("data") or None
