"""
Mağaza (Microsoft Store / Snap Store) ekran görüntülerini uygulamanın örnek hesabıyla (limeobs_qt/demo.py) üretir.
Gerçek hesap, ayar dosyası ya da ağ kullanılmaz: kod build/store_demo'ya kopyalanır (orada ayar/oturum dosyası yoktur)
ve giriş ekranındaki "Örnek hesapla dene" ile açılan demo kullanılır. Ayrıca tüm sayfaları açıp QML uyarılarını
ve demo'dan çıkışta orijinal fonksiyonların geri yüklendiğini denetler.

Kullanım:
  QT_QPA_PLATFORM=offscreen venv/bin/python scripts/store_screenshots.py ÇIKTI_KLASÖRÜ [dark|light]
"""
import runpy
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve()
THEME = sys.argv[2] if len(sys.argv) > 2 else "dark"
SIZE = (1366, 768)
SHOTS = ["home", "schedule", "homework", "exams"]
OTHERS = ["food", "messages", "attendance", "teachers", "announcements", "etut", "classical", "library", "profile"]

DEMO = ROOT / "build" / "store_demo"
shutil.rmtree(DEMO, ignore_errors=True)
(DEMO / "akbim_frontend").mkdir(parents=True)
shutil.copy(ROOT / "akbim_api.py", DEMO)
for p in (ROOT / "akbim_frontend").iterdir():
    if p.suffix in (".py", ".png"):
        shutil.copy(p, DEMO / "akbim_frontend")
shutil.copytree(ROOT / "limeobs_qt", DEMO / "limeobs_qt", ignore=shutil.ignore_patterns("__pycache__"))
OUT.mkdir(parents=True, exist_ok=True)

sys.path[:0] = [str(DEMO), str(DEMO / "akbim_frontend"), str(DEMO / "limeobs_qt")]
sys.argv = ["limeobs"]

import api_bridge  # noqa: E402
from PySide6.QtCore import QTimer, QtMsgType, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

api_bridge.get_saved_theme = lambda *a, **k: THEME
api_bridge.save_theme = lambda *a, **k: None
api_bridge.get_saved_base_url = lambda *a, **k: ""  # giriş ekranından başla

import backend  # noqa: E402
import demo  # noqa: E402

instances = []
_init = backend.Backend.__init__


def init(self, *a, **k):
    _init(self, *a, **k)
    instances.append(self)


backend.Backend.__init__ = init
messages = []


def on_message(mode, ctx, text):
    if mode != QtMsgType.QtDebugMsg and "Fontconfig" not in text:
        messages.append(text)


def find_shell(window):
    stack = [window.contentItem()]
    while stack:
        item = stack.pop()
        if item.property("pages") is not None and item.property("sidebarOpen") is not None:
            return item
        stack.extend(item.childItems())


def run(app):
    window = [w for w in app.topLevelWindows() if w.isVisible()][0]
    window.resize(*SIZE)
    original = api_bridge.fetch_homeworks_list
    instances[0].startDemo()  # "Örnek hesapla dene"

    def tour(tries=0):
        shell = find_shell(window)
        if shell is None:
            if tries > 40:
                print("ANA EKRAN AÇILMADI", flush=True)
                app.quit()
                return
            QTimer.singleShot(250, lambda: tour(tries + 1))
            return
        pages = SHOTS + OTHERS

        def step(k):
            if k >= len(pages):
                instances[0].logout()
                restored = api_bridge.fetch_homeworks_list is original and not demo.active()
                print("ÇIKIŞTA GERİ YÜKLENDİ" if restored else "HATA: ÇIKIŞTA GERİ YÜKLENMEDİ", flush=True)
                print("\n".join(sorted(set(messages))) or "UYARI YOK", flush=True)
                app.quit()
                return
            shell.setProperty("current", pages[k])

            def shot():
                err = (instances[0].page(pages[k]) or {}).get("error")
                if err:
                    print(f"{pages[k]}: {err}", flush=True)
                if pages[k] in SHOTS:
                    window.grabWindow().save(str(OUT / f"{k + 1}_{pages[k]}_{THEME}.png"))
                step(k + 1)
            QTimer.singleShot(2500, shot)
        QTimer.singleShot(1500, lambda: step(0))
    tour()


_exec = QGuiApplication.exec


def exec_with_tour(*_):
    app = QGuiApplication.instance()
    qInstallMessageHandler(on_message)
    QTimer.singleShot(1500, lambda: run(app))
    return _exec()


QGuiApplication.exec = exec_with_tour
QApplication.exec = exec_with_tour
runpy.run_path(str(DEMO / "limeobs_qt" / "main.py"), run_name="__main__")
