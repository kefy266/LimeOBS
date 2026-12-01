"""
PyInstaller çıktısından (dist/LimeOBS) Microsoft Store'a yüklenecek MSIX paketi üretir.

Kullanım (Windows, GitHub Actions'ta):
  python packaging/msix/make_msix.py dist/LimeOBS LimeOBS-Windows-Store.msix

Kimlik bilgileri Partner Center → Uygulama → Ürün yönetimi → Ürün kimliği sayfasından alınır ve
ortam değişkenleriyle verilir (GitHub'da depo değişkeni olarak):
  MSIX_IDENTITY_NAME   ör. 12345KaganEfeTopcu.LimeOBS   (Package/Identity/Name)
  MSIX_PUBLISHER       ör. CN=1A2B3C4D-....              (Package/Identity/Publisher)
  MSIX_PUBLISHER_NAME  ör. Kağan Efe Topçu               (Package/Properties/PublisherDisplayName)

Paket imzasız üretilir: Store yüklerken kendisi imzalar (önceden imzalı paketi reddeder).
"""
import glob
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
STAGE = ROOT / "build" / "msix"

version = re.search(r'VERSION\s*=\s*"([^"]+)"', (ROOT / "limeobs_qt" / "version.py").read_text()).group(1)
parts = (version.split(".") + ["0", "0", "0"])[:3]
msix_version = ".".join(parts) + ".0"  # Store dördüncü sayının 0 olmasını ister

name = os.environ["MSIX_IDENTITY_NAME"]
publisher = os.environ["MSIX_PUBLISHER"]
publisher_name = os.environ["MSIX_PUBLISHER_NAME"]

shutil.rmtree(STAGE, ignore_errors=True)
shutil.copytree(SRC, STAGE / "LimeOBS")
assets = STAGE / "Assets"
assets.mkdir(parents=True)

icon = Image.open(ROOT / "akbim_frontend" / "app_icon.png").convert("RGBA")


def square(size, pad=0.0, fname=None):
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    inner = int(size * (1 - 2 * pad))
    canvas.alpha_composite(icon.resize((inner, inner), Image.LANCZOS), ((size - inner) // 2, (size - inner) // 2))
    canvas.save(assets / fname)


def wide(w, h, fname):
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    inner = int(h * 0.7)
    canvas.alpha_composite(icon.resize((inner, inner), Image.LANCZOS), ((w - inner) // 2, (h - inner) // 2))
    canvas.save(assets / fname)


# Temel boyutlar ve görev çubuğu/başlat menüsü için ölçekler
square(50, 0.0, "StoreLogo.png")
square(150, 0.18, "Square150x150Logo.png")
square(300, 0.18, "Square150x150Logo.scale-200.png")
square(44, 0.0, "Square44x44Logo.png")
square(88, 0.0, "Square44x44Logo.scale-200.png")
for s in (16, 24, 32, 48, 256):
    square(s, 0.0, f"Square44x44Logo.targetsize-{s}.png")
    square(s, 0.0, f"Square44x44Logo.targetsize-{s}_altform-unplated.png")
wide(310, 150, "Wide310x150Logo.png")

manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name="{escape(name)}" Publisher="{escape(publisher)}" Version="{msix_version}" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>LimeOBS</DisplayName>
    <PublisherDisplayName>{escape(publisher_name)}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="tr-TR" />
  </Resources>
  <Applications>
    <Application Id="LimeOBS" Executable="LimeOBS\\LimeOBS.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="LimeOBS" Description="Akbim OBS kullanan okullar için öğrenci uygulaması"
                          BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" />
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <Capability Name="internetClient" />
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
"""
(STAGE / "AppxManifest.xml").write_text(manifest, encoding="utf-8")

# Görev çubuğu ikonlarının farklı ölçekleri için kaynak dizini (resources.pri)
kits = sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\10.*\x64"))
if not kits:
    sys.exit("Windows SDK bulunamadı (makeappx.exe)")
bin_dir = Path(kits[-1])
pri_cfg = STAGE.parent / "priconfig.xml"
subprocess.run([str(bin_dir / "makepri.exe"), "createconfig", "/cf", str(pri_cfg), "/dq", "tr-TR", "/o"], check=True)
subprocess.run([str(bin_dir / "makepri.exe"), "new", "/pr", str(STAGE), "/cf", str(pri_cfg),
                "/of", str(STAGE / "resources.pri"), "/o"], check=True)
subprocess.run([str(bin_dir / "makeappx.exe"), "pack", "/d", str(STAGE), "/p", str(OUT), "/o"], check=True)
print(f"{OUT} hazır (sürüm {msix_version})")
