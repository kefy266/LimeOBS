"""LimeOBS — Qt Quick arayüzü. Çalıştırma: venv/bin/python limeobs_qt/main.py"""
import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QByteArray, QObject, Qt, Slot
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QImage, QPainter
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer

QT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(QT_DIR))
from platform_paths import data_dir  # noqa: E402

if getattr(sys, "frozen", False):
    BUNDLE_DIR = Path(sys._MEIPASS)
else:
    BUNDLE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = data_dir(BUNDLE_DIR)
DATA_DIR.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(BUNDLE_DIR), str(BUNDLE_DIR / "akbim_frontend")]

import akbim_api  # noqa: E402

akbim_api.COOKIE_FILE = str(DATA_DIR / "akbim_session.json")

QT_DIR = BUNDLE_DIR / "limeobs_qt"
sys.path.insert(0, str(QT_DIR))
from backend import Backend  # noqa: E402


class IconProvider(QQuickImageProvider):
    """'image://icon/<ad>?<renk>' → icons.json'daki çizgi ikonu verilen renkte çizer (Orbital'deki gibi)."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.paths = json.loads((QT_DIR / "icons.json").read_text(encoding="utf-8"))

    def requestImage(self, icon_id, size, requested_size):
        name, _, color = icon_id.partition("?")
        qcolor = QColor(color or "#000000")
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
               f'stroke="{qcolor.name(QColor.NameFormat.HexRgb)}" stroke-opacity="{qcolor.alphaF():.3f}" '
               'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
               f'{self.paths.get(name, "")}</svg>')
        side = max(requested_size.width(), requested_size.height(), 18)
        image = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(painter)
        painter.end()
        if size is not None:
            size.setWidth(side)
            size.setHeight(side)
        return image


class Tray(QObject):
    """Sistem tepsisi simgesi: pencereyi açar, çıkış verir ve yeni kayıt bildirimlerini gösterir."""

    def __init__(self, app, icon, backend):
        super().__init__()
        self.app = app
        self.window = None
        self.hidden_once = False
        self.icon = QSystemTrayIcon(icon)
        self.icon.setToolTip("LimeOBS")
        menu = QMenu()
        show = QAction("LimeOBS'u aç", menu)
        show.triggered.connect(self.show_window)
        quit_ = QAction("Çıkış", menu)
        quit_.triggered.connect(app.quit)
        menu.addAction(show)
        menu.addSeparator()
        menu.addAction(quit_)
        self.menu = menu
        self.icon.setContextMenu(menu)
        self.icon.activated.connect(self._activated)
        self.icon.messageClicked.connect(self.show_window)
        backend.desktopNotify.connect(self.notify)
        backend.trayEnabledChanged.connect(lambda: self.icon.setVisible(backend.trayEnabled))
        self.icon.setVisible(backend.trayEnabled)

    def _activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_window()

    @Slot()
    def show_window(self):
        if self.window is not None:
            self.window.show()
            self.window.raise_()
            self.window.requestActivate()

    @Slot(str, str)
    def notify(self, title, body):
        self.icon.showMessage(title, body, self.icon.icon(), 10_000)

    @Slot()
    def window_hidden(self):
        if not self.hidden_once:
            self.hidden_once = True
            self.icon.showMessage("LimeOBS arka planda çalışıyor",
                                  "Yeni ödev ve mesajları buradan bildireceğim. Kapatmak için tepsi simgesinden Çıkış'ı seç.",
                                  self.icon.icon(), 6000)


def headless_check():
    """--bildirim-kontrol: arayüz açmadan yeni kayıtları Telegram'a bildirir (systemd zamanlayıcısı çağırır)."""
    import api_bridge
    import telegram_notify
    akbim_api.BASEURL = api_bridge.get_saved_base_url()
    try:
        n = telegram_notify.check_and_notify(DATA_DIR)
        print(f"LimeOBS bildirim kontrolü: {n} yeni kayıt")
    except telegram_notify.TelegramError as e:
        print(f"LimeOBS bildirim kontrolü: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    if "--bildirim-kontrol" in sys.argv:
        headless_check()
        return
    QGuiApplication.setApplicationName("LimeOBS")
    QGuiApplication.setOrganizationName("LimeOBS")
    # Snap'te masaüstü dosyası <snap>_<uygulama>.desktop adıyla kurulur; pencere ikonu buna göre eşleşir
    QGuiApplication.setDesktopFileName("limeobs_limeobs" if os.environ.get("SNAP_NAME") else "com.kagan.limeobs")
    app = QApplication(sys.argv)  # QSystemTrayIcon için QApplication (Qt Widgets) gerekir
    icon = QIcon(str(BUNDLE_DIR / "akbim_frontend" / "app_icon.png"))
    app.setWindowIcon(icon)
    # Pencere kapanınca Main.qml karar verir: tepsiye gizle ya da Qt.quit()
    app.setQuitOnLastWindowClosed(False)

    backend = Backend(DATA_DIR)
    tray = None
    if QSystemTrayIcon.isSystemTrayAvailable():
        backend.set_tray_available(True)
        tray = Tray(app, icon, backend)
    qmlRegisterSingletonInstance(Backend, "LimeBackend", 1, 0, "App", backend)

    engine = QQmlApplicationEngine()
    engine.addImageProvider("icon", IconProvider())
    engine.addImportPath(str(QT_DIR / "qml"))
    engine.loadFromModule("LimeUI", "Main")
    if not engine.rootObjects():
        sys.exit(1)
    if tray is not None:
        tray.window = engine.rootObjects()[0]
        tray.window.hiddenToTray.connect(tray.window_hidden)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
