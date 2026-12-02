"""
Telefondan QR ile bilgisayarda giriş.

1. Bilgisayar tek kullanımlık giriş anahtarını ve uzaktan oturum kapatma kanalını QR kodda gösterir:
     https://lime.kaganefe.com/eslestir#2.<kimlik>.<anahtar>.<cihaz>.<cihaz-anahtarı>.<ad>
   (# sonrası hiçbir sunucuya gönderilmez)
2. Giriş yapmış telefondaki LimeOBS QR'ı okur, kullanıcı onaylayınca okul adresini, T.C.'yi ve şifreyi bu anahtarla
   AES-256-GCM ile şifreleyip aracı sunucuya bırakır (PUT /v1/pair/<kimlik>; kimlik ek doğrulama verisidir).
3. Bilgisayar 2 saniyede bir yoklar (GET /v1/pair/<kimlik>), şifreli veriyi alıp çözer ve normal girişi yapar.
4. Telefon cihaz kimliğini kendi şifreli kasasında tutar. Kullanıcı mobil uygulamadan kapatırsa bilgisayar
   iptal kanalını görür, kayıtlı kimlik bilgilerini ve açık oturumu siler.

Aracı sunucu anahtarı hiç görmez; şifreli veri bir kez okununca ya da en geç 5 dakikada silinir.
"""
import base64
import io
import json
import os
import platform
import secrets
import time
from pathlib import Path

import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SURE_SN = 300          # QR'ın geçerlilik süresi
SURUM = "2"
KAYIT_DOSYASI = "mobil_baglanti.json"


def _b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _b64u_coz(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class QrOturumu:
    def __init__(self, sunucu: str):
        self.sunucu = sunucu.rstrip("/")
        self.kimlik = _b64u(secrets.token_bytes(16))
        self.anahtar = secrets.token_bytes(32)
        self.cihaz_kimligi = _b64u(secrets.token_bytes(16))
        self.cihaz_anahtari = _b64u(secrets.token_bytes(32))
        sistem = "Windows" if platform.system() == "Windows" else "Linux"
        bilgisayar = platform.node().strip()
        self.cihaz_adi = f"{sistem} • {bilgisayar}" if bilgisayar else f"{sistem} bilgisayar"
        self.baslangic = time.time()

    @property
    def metin(self) -> str:
        ad = _b64u(self.cihaz_adi.encode("utf-8"))
        return (f"{self.sunucu}/eslestir#{SURUM}.{self.kimlik}.{_b64u(self.anahtar)}."
                f"{self.cihaz_kimligi}.{self.cihaz_anahtari}.{ad}")

    def svg_veri_adresi(self) -> str:
        """QR kodu QML Image'ın gösterebileceği data: adresi olarak (her zaman beyaz zemin, siyah kare: okunaklı)."""
        import segno
        buf = io.BytesIO()
        segno.make(self.metin, error="m").save(buf, kind="svg", scale=10, border=2, dark="#000000", light="#ffffff")
        return "data:image/svg+xml;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    @property
    def suresi_doldu(self) -> bool:
        return time.time() - self.baslangic > SURE_SN

    def yokla(self):
        """Telefon bilgileri bıraktıysa çözülmüş sözlüğü döner ({okul, tc, sifre}), yoksa None."""
        r = requests.get(f"{self.sunucu}/v1/pair/{self.kimlik}", timeout=10)
        if r.status_code == 204:
            return None
        r.raise_for_status()
        return self.coz(r.json()["c"])

    @property
    def cihaz_kaydi(self) -> dict:
        return {
            "sunucu": self.sunucu,
            "id": self.cihaz_kimligi,
            "anahtar": self.cihaz_anahtari,
            "ad": self.cihaz_adi,
        }

    def cihazi_kaydet(self):
        """İptal kanalını oluşturur; aynı gizli anahtarla yeniden kayıt iptali geri alamaz."""
        r = requests.put(
            f"{self.sunucu}/v1/device/{self.cihaz_kimligi}",
            json={"name": self.cihaz_adi},
            headers={"X-Device-Secret": self.cihaz_anahtari},
            timeout=10,
        )
        r.raise_for_status()

    def coz(self, sifreli: str) -> dict:
        ham = _b64u_coz(sifreli)
        veri = json.loads(AESGCM(self.anahtar).decrypt(ham[:12], ham[12:], self.kimlik.encode("ascii")))
        if abs(time.time() - float(veri.get("t", 0))) > SURE_SN:
            raise ValueError("QR kodunun süresi dolmuş")
        if not all(isinstance(veri.get(k), str) and veri.get(k) for k in ("okul", "tc", "sifre")):
            raise ValueError("eksik bilgi")
        return veri


def telefon_gibi_sifrele(qr_metni: str, okul: str, tc: str, sifre: str) -> tuple:
    """Telefonun yaptığını yapar (sınama için): (kimlik, şifreli veri)."""
    import os
    _, _, parca = qr_metni.partition("#")
    surum, kimlik, anahtar, *_ = parca.split(".")
    assert surum == SURUM
    nonce = os.urandom(12)
    duz = json.dumps({"okul": okul, "tc": tc, "sifre": sifre, "t": int(time.time())}).encode("utf-8")
    return kimlik, _b64u(nonce + AESGCM(_b64u_coz(anahtar)).encrypt(nonce, duz, kimlik.encode("ascii")))


def cihaz_durumu(kayit: dict) -> bool:
    """True ise telefon bu bilgisayardaki oturumu kapatmıştır."""
    r = requests.get(
        f"{kayit['sunucu']}/v1/device/{kayit['id']}",
        headers={"X-Device-Secret": kayit["anahtar"]},
        timeout=10,
    )
    if r.status_code == 404:
        return False
    r.raise_for_status()
    return bool(r.json().get("revoked"))


def cihazi_kapat(kayit: dict):
    """Bilgisayarda normal çıkış yapıldığında mobil listedeki kaydı da pasifleştir."""
    r = requests.delete(
        f"{kayit['sunucu']}/v1/device/{kayit['id']}",
        headers={"X-Device-Secret": kayit["anahtar"]},
        timeout=10,
    )
    if r.status_code != 404:
        r.raise_for_status()


def kaydi_yaz(data_dir, kayit: dict):
    path = Path(data_dir) / KAYIT_DOSYASI
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(kayit, file, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def kaydi_oku(data_dir):
    try:
        kayit = json.loads((Path(data_dir) / KAYIT_DOSYASI).read_text(encoding="utf-8"))
        if all(isinstance(kayit.get(k), str) and kayit[k] for k in ("sunucu", "id", "anahtar", "ad")):
            return kayit
    except (OSError, ValueError, TypeError):
        pass
    return None


def kaydi_sil(data_dir):
    (Path(data_dir) / KAYIT_DOSYASI).unlink(missing_ok=True)
