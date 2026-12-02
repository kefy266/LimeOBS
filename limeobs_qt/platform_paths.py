"""Windows ve Linux için kullanıcıya ait uygulama dizinleri."""
import os
import sys
from pathlib import Path


def data_dir(bundle_dir, frozen=None, platform=None, environ=None, home=None):
    """Paketli uygulamada kullanıcı verisi, kaynak çalıştırmada proje dizini."""
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if not frozen:
        return Path(bundle_dir)

    platform = platform or sys.platform
    environ = os.environ if environ is None else environ
    home = Path.home() if home is None else Path(home)
    if platform.startswith("win"):
        base = environ.get("APPDATA") or environ.get("LOCALAPPDATA")
        return Path(base) / "LimeOBS" if base else home / "AppData" / "Roaming" / "LimeOBS"
    if platform.startswith("linux"):
        base = environ.get("XDG_CONFIG_HOME")
        return Path(base) / "limeobs" if base else home / ".config" / "limeobs"
    raise RuntimeError("LimeOBS yalnızca Windows ve Linux üzerinde destekleniyor.")


def update_cache_dir(platform=None, environ=None, home=None):
    """Güncelleme paketleri için RAM tabanlı /tmp yerine kalıcı disk önbelleği."""
    platform = platform or sys.platform
    environ = os.environ if environ is None else environ
    home = Path.home() if home is None else Path(home)
    if platform.startswith("win"):
        base = environ.get("LOCALAPPDATA") or environ.get("APPDATA")
        root = Path(base) if base else home / "AppData" / "Local"
        return root / "LimeOBS" / "updates"
    if platform.startswith("linux"):
        base = environ.get("XDG_CACHE_HOME")
        root = Path(base) if base else home / ".cache"
        return root / "limeobs" / "updates"
    raise RuntimeError("Bu platformda otomatik güncelleme desteklenmiyor.")
