"""
Örnek hesap (demo): okul hesabı olmadan uygulamayı denemek için uydurma verilerle çalışır.

- Giriş ekranındaki "Örnek hesapla dene" düğmesi ya da aşağıdaki test bilgileri demo'yu açar.
- Demo açıkken api_bridge'in OBS'e bağlanan ve kayıtlı girişe/oturuma dokunan fonksiyonları geçici olarak
  uydurma veri döndüren sürümleriyle değiştirilir: ağa çıkılmaz, gerçek kayıtlı giriş silinmez ya da değişmez.
- Çıkış yapınca orijinal fonksiyonlar geri yüklenir.

Mağaza incelemesi için test bilgileri (yalnızca uygulamanın içinde tanınır, gerçek bir hesap değildir):
  okul adresi: demo.limeobs   T.C.: 11111111111   şifre: demo1234
"""
from datetime import date, timedelta

import api_bridge

DEMO_SCHOOL = "demo.limeobs"
DEMO_TC = "11111111111"
DEMO_PASSWORD = "demo1234"

_saved = {}


def is_demo_login(school, tc, password):
    s = (school or "").strip().lower().replace("https://", "").replace("http://", "").rstrip("/")
    return s == DEMO_SCHOOL and (tc or "").strip() == DEMO_TC and (password or "").strip() == DEMO_PASSWORD


def active():
    return bool(_saved)


# ---------------------------------------------------------------- uydurma veriler

SLOTS = ["08:30 - 09:10", "09:20 - 10:00", "10:10 - 10:50", "11:00 - 11:40", "11:50 - 12:30",
         "13:20 - 14:00", "14:10 - 14:50"]
WEEK = {
    1: [("ZEYNEP ARSLAN", "TÜRKÇE"), ("ZEYNEP ARSLAN", "TÜRKÇE"), ("MURAT KOÇ", "MATEMATİK"), ("MURAT KOÇ", "MATEMATİK"),
        ("ELİF ŞAHİN", "FEN BİLİMLERİ"), ("CAN AYDIN", "İNGİLİZCE"), ("SELİN ÖZ", "BEDEN EĞİTİMİ")],
    2: [("MURAT KOÇ", "MATEMATİK"), ("ELİF ŞAHİN", "FEN BİLİMLERİ"), ("ELİF ŞAHİN", "FEN BİLİMLERİ"),
        ("AHMET YILDIZ", "T.C. İNKILAP TARİHİ"), ("ZEYNEP ARSLAN", "TÜRKÇE"), ("CAN AYDIN", "İNGİLİZCE"), ("BURAK DEMİR", "BİLİŞİM")],
    3: [("CAN AYDIN", "İNGİLİZCE"), ("CAN AYDIN", "İNGİLİZCE"), ("MURAT KOÇ", "MATEMATİK"), ("HASAN ÇELİK", "DİN KÜLTÜRÜ"),
        ("ELİF ŞAHİN", "FEN BİLİMLERİ"), ("ZEYNEP ARSLAN", "TÜRKÇE"), ("AYŞE KURT", "MÜZİK")],
    4: [("AHMET YILDIZ", "T.C. İNKILAP TARİHİ"), ("ZEYNEP ARSLAN", "TÜRKÇE"), ("MURAT KOÇ", "MATEMATİK"),
        ("MURAT KOÇ", "MATEMATİK"), ("NUR ACAR", "GÖRSEL SANATLAR"), ("ELİF ŞAHİN", "FEN BİLİMLERİ"), ("HASAN ÇELİK", "DİN KÜLTÜRÜ")],
    5: [("ELİF ŞAHİN", "FEN BİLİMLERİ"), ("MURAT KOÇ", "MATEMATİK"), ("ZEYNEP ARSLAN", "TÜRKÇE"), ("CAN AYDIN", "İNGİLİZCE"),
        ("AHMET YILDIZ", "T.C. İNKILAP TARİHİ"), ("SELİN ÖZ", "BEDEN EĞİTİMİ"), ("SELİN ÖZ", "BEDEN EĞİTİMİ")],
}
TEACHERS = sorted({t for day in WEEK.values() for t in day}, key=lambda t: t[1])


def _d(n):
    return (date.today() + timedelta(days=n)).isoformat()


def _index():
    today = date.today()
    return {"data": {
        "lessonSchedule": {"data": {
            "xInfo": [[s] for s in SLOTS],
            "data": [{"x": x, "y": y, "text": list(t)} for y, day in WEEK.items() for x, t in enumerate(day, start=1)],
        }},
        "announcementList": [
            {"title": "Veli toplantısı", "createDate": (today - timedelta(days=2)).strftime("%d.%m.%Y"),
             "content": "Dönem sonu veli toplantımız cuma günü saat 15.00'te okulumuzda yapılacaktır."},
            {"title": "Kitap okuma etkinliği", "createDate": (today - timedelta(days=5)).strftime("%d.%m.%Y"),
             "content": "Her sabah ilk derste 20 dakikalık okuma saatimiz devam ediyor."},
        ],
        "eventList": [],
    }}


def _homeworks():
    return [
        {"id": 1, "title": "Üslü ifadeler alıştırmaları (s. 42-45)", "lesson": "MATEMATİK", "teaNameSurname": "MURAT KOÇ",
         "status": 0, "statusName": "Teslim edilmedi", "endDate": _d(1), "hasAttachFile": False},
        {"id": 2, "title": "DNA ve genetik kod kavram haritası", "lesson": "FEN BİLİMLERİ", "teaNameSurname": "ELİF ŞAHİN",
         "status": 0, "statusName": "Teslim edilmedi", "endDate": _d(3), "hasAttachFile": False},
        {"id": 3, "title": "Okuduğun kitabın özeti", "lesson": "TÜRKÇE", "teaNameSurname": "ZEYNEP ARSLAN",
         "status": 0, "statusName": "Teslim edilmedi", "endDate": _d(6), "hasAttachFile": False},
        {"id": 4, "title": "Unit 4 – Online Friendship kelime listesi", "lesson": "İNGİLİZCE", "teaNameSurname": "CAN AYDIN",
         "status": 0, "statusName": "Teslim edilmedi", "endDate": _d(8), "hasAttachFile": False},
        {"id": 5, "title": "Bir Kahraman Doğuyor ünitesi soruları", "lesson": "T.C. İNKILAP TARİHİ",
         "teaNameSurname": "AHMET YILDIZ", "status": 1, "statusName": "Teslim edildi", "endDate": _d(-2), "hasAttachFile": False},
        {"id": 6, "title": "Kareköklü ifadeler test 3", "lesson": "MATEMATİK", "teaNameSurname": "MURAT KOÇ",
         "status": 1, "statusName": "Teslim edildi", "endDate": _d(-6), "hasAttachFile": False},
    ]


def _homework_detail(hw_id, *a, **k):
    h = next((h for h in _homeworks() if h["id"] == hw_id), None)
    if not h:
        return {}
    return dict(h, startDate=_d(-7), description="Bu örnek hesaptaki bir ödevdir. Gerçek hesabında öğretmeninin "
                                                 "yazdığı açıklama ve ekler burada görünür.", teacherComment="")


def _exam(eid, name, days_ago, point, net, dg, yn, sd, gd):
    return {"examId": eid, "examName": name, "examDate": (date.today() - timedelta(days=days_ago)).strftime("%d.%m.%Y"),
            "point": str(point).replace(".", ","), "net": str(net).replace(".", ","), "dogru": dg, "yanlis": yn,
            "bos": 90 - dg - yn, "questionCount": 90, "successRate": round(net / 90 * 100), "SD": str(sd),
            "GD": str(gd), "isTarama": False}


def _exams(*a, **k):
    return [_exam(11, "LGS Deneme 1", 62, 401.25, 66.33, 71, 14, 9, 41),
            _exam(12, "LGS Deneme 2", 41, 428.6, 72.0, 76, 12, 6, 28),
            _exam(13, "LGS Deneme 3", 20, 447.9, 76.67, 80, 10, 4, 17),
            _exam(14, "LGS Deneme 4", 6, 463.15, 80.33, 82, 5, 2, 9)]


_TOPICS = [
    ("TÜRKÇE", ["SÖZCÜKTE ANLAM", "CÜMLEDE ANLAM", "PARAGRAFTA ANA DÜŞÜNCE", "SÖZEL MANTIK", "FİİLİMSİLER"]),
    ("MATEMATİK", ["ÇARPANLAR VE KATLAR", "ÜSLÜ İFADELER", "KAREKÖKLÜ İFADELER", "VERİ ANALİZİ", "OLASILIK"]),
    ("DİN. KÜL.", ["KADER İNANCI", "ZEKAT VE SADAKA"]),
    ("FEN VE TEKN.", ["MEVSİMLER VE İKLİM", "DNA VE GENETİK KOD", "BASINÇ", "MADDE VE ENDÜSTRİ"]),
    ("SOSYAL BİL.", ["KÜLTÜR VE MİRAS", "ÜRETİM, DAĞITIM VE TÜKETİM"]),
    ("Y.DİL", ["FRIENDSHIP", "TEEN LIFE"]),
]


def _report(eid, *a, **k):
    import random
    q_counts = [20, 20, 10, 20, 10, 10]
    averages = [13.4, 10.9, 7.1, 12.8, 7.4, 7.0]
    table = {11: [15, 14, 7, 14, 8, 8], 12: [16, 15, 8, 15, 8, 9], 13: [17, 16, 8, 16, 9, 9], 14: [18, 17, 9, 16, 9, 10]}
    rnd = random.Random(eid)
    out = {"ogrSaySube": 28, "ogrSay": 164, "kitapcik": "AAAAAA", "O7": round(sum(averages), 2)}
    subanal = []
    for i, (q, c) in enumerate(zip(q_counts, table.get(eid, table[14])), start=1):
        y = max(0, (q - c) // 2)
        out.update({f"SR{i}": q, f"D{i}": c, f"Y{i}": y, f"N{i}": round(c - y / 3, 2), f"O{i}": averages[i - 1]})
        # Cevap anahtarı ve işaretleme: büyük harf doğru, küçük harf yanlış, boşluk boş
        key = "".join(rnd.choice("ABCD") for _ in range(q))
        states = ["d"] * c + ["y"] * y + ["b"] * (q - c - y)
        rnd.shuffle(states)
        marks = "".join(kc if st == "d" else " " if st == "b" else rnd.choice([x for x in "abcd" if x != kc.lower()])
                        for kc, st in zip(key, states))
        out.update({f"SC{i}": key, f"OC{i}": marks})
        lesson, names = _TOPICS[i - 1]
        for j, name in enumerate(names):
            part = states[j::len(names)]
            dg, yn = part.count("d"), part.count("y")
            subanal.append({"lesson": lesson, "konuAd": name, "SSay": len(part), "Dog": dg, "Yan": yn,
                            "Bas": round(dg * 100 / len(part))})
    return {"success": True, "data": out, "subanal": subanal}


def _messages(*a, **k):
    today = date.today()
    inbox = [{"id": 1, "sender": "Murat Koç", "mailTitle": "Deneme sonuçları",
              "mailPreview": "Merhaba, son denemede matematik netin yükselmiş, tebrikler!",
              "sendDate": (today - timedelta(days=1)).strftime("%d.%m.%Y 10:20"), "readDate": None, "canReply": False}]
    return inbox, [], None


def _attendance(*a, **k):
    return {"charts": {"attendanceGraph5": {"series": [{"data": [
        {"name": "Geldi", "value": 412}, {"name": "Gelmedi (Özürlü)", "value": 6}, {"name": "Geç geldi", "value": 2}]}]}},
        "absence_list": [], "periods": [{"description": "1. Dönem"}]}


def menus():
    """Backend._menus yerine: bu ve gelecek haftanın örnek yemek listesi."""
    from backend import DAY_NAMES, MONTHS
    meals = [["Mercimek Çorbası", "Fırında Tavuk Baget", "Sebzeli Bulgur Pilavı", "Cacık"],
             ["Ezogelin Çorbası", "Etli Kuru Fasulye", "Pirinç Pilavı", "Turşu"],
             ["Domates Çorbası", "Izgara Köfte", "Fırın Patates", "Ayran"],
             ["Tarhana Çorbası", "Sebzeli Makarna", "Yoğurt", "Elma"],
             ["Yayla Çorbası", "Tavuk Sote", "Bulgur Pilavı", "Sütlaç"]]
    today = date.today()
    start = today - timedelta(days=today.weekday())
    weeks = []
    for w in range(2):
        days = []
        for i in range(5):
            dd = start + timedelta(days=7 * w + i)
            days.append({"date": f"{dd.day} {MONTHS[dd.month - 1]} {dd.year} {DAY_NAMES[i]}", "meals": meals[i]})
        weeks.append({"week_num": w + 1, "days": days})
    return weeks


def _none(*a, **k):
    return None


PATCHES = {
    "ensure_valid_session": lambda *a, **k: True,
    "check_session_status": lambda *a, **k: True,
    "is_session_active": lambda *a, **k: True,
    "get_adaptive_profile_data": lambda *a, **k: {"role": "Öğrenci", "student_name": "DENİZ YILMAZ",
                                                  "student_class": "8-A", "student_no": "1207", "raw_fields": {}},
    "get_school_metadata": lambda *a, **k: {"school_name": "Örnek Ortaokulu (örnek hesap)", "academic_term": "2026-2027"},
    "get_adaptive_index_data": lambda *a, **k: _index(),
    "fetch_homeworks_list": lambda *a, **k: _homeworks(),
    "fetch_homework_detail": _homework_detail,
    "fetch_all_student_exams": _exams,
    "fetch_exam_report": _report,
    "fetch_messages_data": _messages,
    "fetch_attendance_data": _attendance,
    "fetch_teachers_data": lambda *a, **k: [{"teaNameSurname": n, "lesson": l} for n, l in TEACHERS],
    "fetch_food_list_data": lambda *a, **k: {},
    "download_homework_attachment": lambda *a, **k: (None, "Örnek hesapta dosya yok."),
    "send_mail_message": lambda *a, **k: {"success": False, "msg": "Örnek hesapta mesaj gönderilemez."},
    "change_user_password": lambda *a, **k: {"success": False, "msg": "Örnek hesapta şifre değiştirilemez."},
    # Gerçek kayıtlı girişe ve oturuma dokunmasın
    "save_credentials": _none,
    "clear_saved_credentials": _none,
    "clear_active_session": _none,
    "set_base_url": _none,
    "reset_session_expired_flag": _none,
}
# Geri kalan OBS'ten veri çeken her şey boş döner (ağa çıkılmaz)
_GENERIC = ("fetch_", "search_", "get_student_general_report", "get_cached_exam_dashboard_meta", "get_nav_metadata")


def enable():
    if _saved:
        return
    names = set(PATCHES)
    names |= {n for n in dir(api_bridge) if n.startswith(_GENERIC) and callable(getattr(api_bridge, n))}
    for name in names:
        if hasattr(api_bridge, name):
            _saved[name] = getattr(api_bridge, name)
            setattr(api_bridge, name, PATCHES.get(name, _none))


def disable():
    for name, fn in _saved.items():
        setattr(api_bridge, name, fn)
    _saved.clear()
