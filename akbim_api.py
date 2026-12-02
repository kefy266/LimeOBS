from bs4 import BeautifulSoup
import requests
import json
import os
from pathlib import Path


BASEURL = ""  # okul OBS adresi; girişte kullanıcı belirler (api_bridge.set_base_url)

class _TimeoutSession(requests.Session):
    """Zaman aşımı verilmeyen isteklerin sunucu yanıt vermediğinde sonsuza kadar beklemesini önler."""
    DEFAULT_TIMEOUT = 10

    def request(self, *args, **kwargs):
        kwargs.setdefault("timeout", self.DEFAULT_TIMEOUT)
        return super().request(*args, **kwargs)


session = _TimeoutSession()

COOKIE_FILE = "akbim_session.json"
_COOKIE_FORMAT_VERSION = 1


# =========================
# SESSION KAYDET
# =========================

def save_session():
    """Oturum çerezlerini çalıştırılabilir serileştirme kullanmadan atomik olarak kaydet."""
    path = Path(COOKIE_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    cookies = []
    for cookie in session.cookies:
        cookies.append({
            "name": cookie.name,
            "value": cookie.value,
            "domain": cookie.domain,
            "path": cookie.path,
            "secure": cookie.secure,
            "expires": cookie.expires,
            "rest": dict(cookie._rest),
        })

    temporary = path.with_name(f".{path.name}.tmp")
    try:
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump({"version": _COOKIE_FORMAT_VERSION, "cookies": cookies}, file)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


# =========================
# SESSION YÜKLE
# =========================

def load_session():
    """JSON çerez deposunu yükle; eksik veya bozuk dosyada oturumu değiştirme."""
    path = Path(COOKIE_FILE)
    if not path.exists():
        return False

    try:
        if path.stat().st_size > 1_000_000:
            return False
        with open(path, "r", encoding="utf-8") as file:
            payload = json.load(file)
        if payload.get("version") != _COOKIE_FORMAT_VERSION or not isinstance(payload.get("cookies"), list):
            return False

        loaded = requests.cookies.RequestsCookieJar()
        for item in payload["cookies"]:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                return False
            if not isinstance(item.get("value"), str):
                return False
            loaded.set_cookie(requests.cookies.create_cookie(
                name=item["name"],
                value=item["value"],
                domain=item.get("domain") or "",
                path=item.get("path") or "/",
                secure=bool(item.get("secure")),
                expires=item.get("expires"),
                rest=item.get("rest") if isinstance(item.get("rest"), dict) else {},
            ))
    except (OSError, ValueError, TypeError):
        return False

    session.cookies.clear()
    session.cookies.update(loaded)
    return True


# =========================
# SESSION KONTROL
# =========================

def check_session():

    response = session.get(
        f"{BASEURL}/require/menuLoader.php"
    )

    return "window.obsNavData = " in response.text


# =========================
# GİRİŞ
# =========================

def login(tc, password):

    data = {
        "request": "login",
        "loginAs": "standard",
        "isRegister": "0",
        "username": tc,
        "password": password,
        "newUser": "0"
    }

    response = session.post(
        f"{BASEURL}/require/class/login.php",
        data=data
    )

    return response.json()


# =========================
# ANA VERİLER
# =========================

def load_index():

    response = session.post(
        f"{BASEURL}/pages/student/require/indexAction.php",
        data={
            "request": "loadIndex"
        }
    )

    return response.json()


def ensure_login():
    """Kayıtlı oturumu yükler, gerekirse kullanıcıdan giriş ister."""
    load_session()
    if check_session():
        print("Akbim oturumu geçerli.")
        return True

    print("Akbim oturumu bulunamadı veya süresi dolmuş.")
    tc = input("TC: ")
    password = input("Password: ")
    result = login(tc, password)
    if result.get("success"):
        save_session()
        return True
    print("Giriş başarısız.")
    return False


# =========================
# SALT-OKUNUR VERİ GETİRİCİLERİ (READ-ONLY)
# =========================

def get_student_profile():
    """Öğrenci ve veli profil bilgilerini çeker."""
    try:
        res = session.get(f"{BASEURL}/pages/student/profile.php")
        if not res.ok:
            return {"error": "Profil sayfasına ulaşılamadı."}
        soup = BeautifulSoup(res.text, "html.parser")
        profile = {}

        student_title = next(
            (h3 for h3 in soup.find_all("h3") if "Öğrenci Bilgileri" in h3.get_text(" ", strip=True)),
            None
        )
        if student_title:
            for el in student_title.find_all_next():
                if el.name == "h3" and "Veli Bilgileri" in el.get_text(" ", strip=True):
                    break
                if el.name == "dt":
                    label = el.get_text(strip=True)
                    dd = el.find_next_sibling("dd")
                    if dd:
                        profile[label] = dd.get_text(strip=True)

        parent_title = next(
            (h3 for h3 in soup.find_all("h3") if "Veli Bilgileri" in h3.get_text(" ", strip=True)),
            None
        )
        if parent_title:
            for dt in parent_title.find_all_next("dt"):
                label = "Veli " + dt.get_text(strip=True)
                dd = dt.find_next_sibling("dd")
                if dd:
                    profile[label] = dd.get_text(strip=True)
                break

        return profile
    except Exception as e:
        return {"error": str(e)}


def homeworks():
    response = session.get(f"{BASEURL}/obsapi/homework/getHomeworkList")
    return response.json()


# =========================
# MESAJ / POSTA İŞLEMLERİ
# =========================

def search_receivers(query):
    """
    Öğretmen veya okul yöneticisi arar.
    Örnek dönüş: [{'userType': 3, 'userId': 785, 'nameSurname': 'ALEV KORKMAZ', 'type': 'Öğretmen'}]
    """
    try:
        response = session.get(
            f"{BASEURL}/obsapi/mail/getReceiverList",
            params={"q": query}
        )
        if response.ok:
            return response.json().get("data", [])
    except Exception as e:
        print(f"Alıcı arama hatası: {e}")
    return []


def send_mail(title, content, receiver_user_type, receiver_user_id, reply_id=""):
    """
    Öğretmene veya yöneticiye mesaj/posta gönderir.
    - title: Mesaj başlığı (en az 5, en fazla 100 karakter)
    - content: Mesaj içeriği (en az 10, en fazla 5000 karakter)
    - receiver_user_type: 3 (Öğretmen) veya 4 (Yönetici)
    - receiver_user_id: Öğretmenin sistemdeki userId'si
    - reply_id: Yanıt veriliyorsa önceki mesajın ID'si, yeni mesajsa ""
    """
    receivers_json = json.dumps([
        {"type": str(receiver_user_type), "id": str(receiver_user_id)}
    ])

    data = {
        "title": title,
        "content": content,
        "receivers": receivers_json,
        "canReply": "true",
        "shouldReply": "false",
        "replyId": reply_id
    }

    try:
        response = session.post(
            f"{BASEURL}/obsapi/mail/sendMail",
            data=data,
            headers={"X-Requested-With": "XMLHttpRequest"}
        )
        if response.ok:
            return response.json()
        return {"success": False, "msg": f"Sunucu hatası: {response.status_code}"}
    except Exception as e:
        return {"success": False, "msg": str(e)}

