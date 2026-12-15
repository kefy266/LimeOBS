# -*- mode: python ; coding: utf-8 -*-
# LimeOBS (Qt Quick) için Windows ve Linux PyInstaller tanımı.
# Kullanım: pyinstaller --noconfirm --clean limeobs.spec
import sys
from pathlib import Path

ROOT = Path(SPECPATH)
IS_WIN = sys.platform.startswith("win")

# Uygulama dosyaları main.py'nin beklediği düzende paketlenir: <paket>/akbim_frontend, <paket>/limeobs_qt
datas = [
    (str(ROOT / "akbim_api.py"), "."),
    (str(ROOT / "akbim_frontend" / "app_icon.png"), "akbim_frontend"),
    (str(ROOT / "limeobs_qt" / "icons.json"), "limeobs_qt"),
    (str(ROOT / "limeobs_qt" / "qml"), "limeobs_qt/qml"),
]
datas += [(str(p), "akbim_frontend") for p in (ROOT / "akbim_frontend").glob("*.py")]
datas += [(str(p), "limeobs_qt") for p in (ROOT / "limeobs_qt").glob("*.py")]

binaries = []
hiddenimports = [
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtSvg", "PySide6.QtNetwork", "PySide6.QtMultimedia", "PySide6.QtWidgets",
    "pypdf", "bs4", "requests", "segno",
    # backend ve yardımcı modüller yol eklenerek içe aktarıldığı için açıkça belirtilir
    "api_bridge", "ai_assistant", "school_calendar", "food_menu", "security", "backend", "schedule_pdf",
    "updater", "version", "demo", "qr_login", "platform_paths", "exam_report", "ods",
    "telegram_notify",
]
if IS_WIN:
    hiddenimports += ["keyring.backends.Windows"]
else:
    hiddenimports += [
        "jeepney", "jeepney.io.blocking",
        "keyring.backends.SecretService", "keyring.backends.kwallet", "keyring.backends.libsecret",
    ]

a = Analysis(
    [str(ROOT / "limeobs_qt" / "main.py")],
    pathex=[str(ROOT), str(ROOT / "akbim_frontend"), str(ROOT / "limeobs_qt")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=[
        "tkinter", "flask", "gi", "PySide6.QtWebEngineCore", "PySide6.Qt3DCore",
        "keyring.backends.macOS", "keyring.testing", "jeepney.tests", "jeepney.io.tests",
    ],
    noarchive=False,
)
if not IS_WIN:
    # Linux: fontconfig/freetype sistemdekiyle kullanılır; paketlenen eski sürüm yeni sistem yapılandırmasını
    # okuyamayıp uyarı basıyor ve yazı tipi seçimini bozabiliyor.
    a.binaries = [b for b in a.binaries if not b[0].startswith(("libfontconfig", "libfreetype"))]
pyz = PYZ(a.pure)

if IS_WIN:
    # Windows: onedir taşınabilir klasör (Smart App Control engellerini önlemek için)
    exe = EXE(
        pyz, a.scripts, [],
        exclude_binaries=True,
        name="LimeOBS",
        icon=str(ROOT / "akbim_frontend" / "app_icon.ico"),
        console=False,
        upx=False,
    )
    coll = COLLECT(exe, a.binaries, a.datas, name="LimeOBS", upx=False)
else:
    exe = EXE(
        pyz, a.scripts, [],
        exclude_binaries=True,
        name="limeobs-bin",
        console=False,
        upx=False,
    )
    coll = COLLECT(exe, a.binaries, a.datas, name="limeobs-bin", upx=False)
