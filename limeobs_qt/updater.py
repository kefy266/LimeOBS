"""
LimeOBS masaüstü otomatik güncelleme.

- Paketli sürüm (Linux AppImage / Windows taşınabilir): GitHub'daki son sürümü denetler, yeni ise kendi
  platformunun dosyasını indirir, uygulama kapanınca eskisinin yerine koyar ve yeniden başlatır.
- Kaynak koddan çalışma (git deposu): diskteki kod çalışan koddan yeniyse (version.py değişmişse) yeniden başlatmayı
  önerir. Pencere kapatılınca tepside kalan uygulama böylece eski kodla günlerce çalışmaz.
Kişisel veri gönderilmez; yalnızca GitHub'ın herkese açık sürüm bilgisi okunur.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import requests

from platform_paths import update_cache_dir
from version import VERSION

REPO = "kefy266/LimeOBS"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
FROZEN = getattr(sys, "frozen", False)
SOURCE_VERSION_FILE = Path(__file__).resolve().parent / "version.py"


def _tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)


def _asset_name():
    if sys.platform.startswith("win"):
        return "LimeOBS-Windows-Portable.zip"
    if sys.platform.startswith("linux") and os.environ.get("APPIMAGE"):
        return "LimeOBS-x86_64.AppImage"
    return None


def store_package():
    """Windows'ta Microsoft Store (MSIX) paketinden mi çalışıyoruz? Store sürümünü Store günceller."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        length = ctypes.c_uint32(0)
        # Paket kimliği yoksa APPMODEL_ERROR_NO_PACKAGE (15700) döner
        return ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(length), None) != 15700
    except Exception:
        return "\\WindowsApps\\" in sys.executable


def mode():
    """'paket', 'kaynak' ya da None (güncellenemez: ör. AppImage dışı Linux paketi ya da Store sürümü)."""
    if not FROZEN:
        return "kaynak"
    if store_package():
        return None
    return "paket" if _asset_name() else None


def check():
    """Döner: {"version", "notes", "url", "size"} ya da güncel ise None. Hata olursa istisna fırlatır."""
    if mode() == "kaynak":
        text = SOURCE_VERSION_FILE.read_text(encoding="utf-8")
        disk = re.search(r'VERSION\s*=\s*"([^"]+)"', text)
        disk = disk.group(1) if disk else VERSION
        if _tuple(disk) > _tuple(VERSION):
            return {"version": disk, "notes": "Kaynak kod güncellendi; yeniden başlatınca yeni sürüm açılır.",
                    "url": "", "size": 0}
        return None
    if mode() is None:
        return None
    res = requests.get(API, timeout=15, headers={"Accept": "application/vnd.github+json", "User-Agent": "LimeOBS"})
    res.raise_for_status()
    rel = res.json()
    latest = (rel.get("tag_name") or "").lstrip("v")
    if _tuple(latest) <= _tuple(VERSION):
        return None
    asset = next((a for a in rel.get("assets") or [] if a.get("name") == _asset_name()), None)
    if not asset:
        return None
    return {"version": latest, "notes": (rel.get("body") or "").strip()[:600],
            "url": asset["browser_download_url"], "size": asset.get("size") or 0}


def download(info, progress=lambda done, total: None):
    """Güncellemeyi disk önbelleğine indirir; yarım indirmeyi geride bırakmaz."""
    asset = _asset_name()
    if not asset:
        raise RuntimeError("Bu kurulum otomatik güncellenemiyor.")
    cache = update_cache_dir()
    cache.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="limeobs-", dir=cache))
    target = folder / asset
    partial = target.with_suffix(target.suffix + ".part")
    try:
        with requests.get(info["url"], stream=True, timeout=(15, 60), headers={"User-Agent": "LimeOBS"}) as res:
            res.raise_for_status()
            total = int(res.headers.get("Content-Length") or info.get("size") or 0)
            done = 0
            with open(partial, "wb") as file:
                for chunk in res.iter_content(1 << 16):
                    if not chunk:
                        continue
                    file.write(chunk)
                    done += len(chunk)
                    progress(done, total)
            if total and done != total:
                raise IOError(f"Güncelleme eksik indi ({done}/{total} bayt).")
        os.replace(partial, target)
        return target
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def _extract_windows_update(archive, destination):
    """ZIP kaynağının hedef klasör dışına yazmasını engeller ve beklenen EXE'yi doğrular."""
    destination = Path(destination)
    with zipfile.ZipFile(archive) as package:
        total = 0
        for member in package.infolist():
            path = PurePosixPath(member.filename.replace("\\", "/"))
            if path.is_absolute() or ".." in path.parts or (path.parts and path.parts[0].endswith(":")):
                raise ValueError("Güncelleme arşivinde güvensiz dosya yolu var.")
            total += member.file_size
            if total > 1_000_000_000:
                raise ValueError("Güncelleme arşivi beklenenden büyük.")
        package.extractall(destination)
    executable = destination / "LimeOBS" / "LimeOBS.exe"
    if not executable.is_file():
        raise ValueError("Güncelleme arşivinde LimeOBS.exe bulunamadı.")
    return executable


def restart_source():
    """Kaynak koddan çalışırken aynı komutla yeniden başlar."""
    subprocess.Popen([sys.executable, *sys.argv], start_new_session=True)


def install_and_restart(downloaded):
    """İndirilen paketi yerleştirir ve yeni sürümü başlatır. Çağıran taraf ardından uygulamadan çıkmalıdır."""
    downloaded = Path(downloaded)
    if os.environ.get("APPIMAGE"):
        current = Path(os.environ["APPIMAGE"])
        tmp = current.with_name(current.name + ".yeni")
        shutil.copyfile(downloaded, tmp)
        tmp.chmod(0o755)
        os.replace(tmp, current)  # çalışan AppImage'ın üzerine yazmak güvenlidir (dosya bağlı kalır)
        subprocess.Popen([str(current)], start_new_session=True)
        return

    pid = os.getpid()
    work = downloaded.parent
    if sys.platform.startswith("win"):
        extracted = work / "yeni"
        _extract_windows_update(downloaded, extracted)
        app_dir = Path(sys.executable).resolve().parent
        exe = app_dir / Path(sys.executable).name
        script = work / "guncelle.bat"
        script.write_text(
            "@echo off\r\n"
            f":bekle\r\ntasklist /FI \"PID eq {pid}\" | find \"{pid}\" >nul && (timeout /t 1 >nul & goto bekle)\r\n"
            f"robocopy \"{extracted / 'LimeOBS'}\" \"{app_dir}\" /MIR /NJH /NJS /NFL /NDL >nul\r\n"
            "if errorlevel 8 exit /b 1\r\n"
            f"start \"\" \"{exe}\"\r\n",
            encoding="utf-8")
        subprocess.Popen(["cmd", "/c", str(script)], creationflags=0x08000000)  # CREATE_NO_WINDOW
        return
    raise RuntimeError("Bu kurulum otomatik güncellenemiyor.")
