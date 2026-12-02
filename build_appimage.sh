#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
APPDIR="$PROJECT_DIR/build-appimage/LimeOBS.AppDir"
OUT_DIR="$PROJECT_DIR/dist_appimage"
ICON_SRC="$PROJECT_DIR/akbim_frontend/app_icon.png"
IM="$(command -v magick || command -v convert)"
APPIMAGETOOL="$PROJECT_DIR/tools/squashfs-root/AppRun"

if [ -z "$IM" ]; then
    echo "HATA: ImageMagick (magick veya convert) bulunamadı." >&2
    exit 1
fi
if [ ! -x "$APPIMAGETOOL" ]; then
    echo "HATA: appimagetool bulunamadı: $APPIMAGETOOL" >&2
    exit 1
fi

echo "=== 1. Temizlik ve Dizin Yapısı Hazırlığı ==="
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/share/applications"
mkdir -p "$APPDIR/usr/share/metainfo"
mkdir -p "$OUT_DIR"

# Standart hicolor ikon boyutlarını oluşturalım
for size in 16 24 32 48 64 128 256 512; do
    mkdir -p "$APPDIR/usr/share/icons/hicolor/${size}x${size}/apps"
    "$IM" "$ICON_SRC" -resize "${size}x${size}" "$APPDIR/usr/share/icons/hicolor/${size}x${size}/apps/limeobs.png"
    cp "$APPDIR/usr/share/icons/hicolor/${size}x${size}/apps/limeobs.png" "$APPDIR/usr/share/icons/hicolor/${size}x${size}/apps/com.kagan.limeobs.png"
done

# Root seviyesi ikonlar (AppImage standardı)
"$IM" "$ICON_SRC" -resize 256x256 "$APPDIR/limeobs.png"
"$IM" "$ICON_SRC" -resize 256x256 "$APPDIR/com.kagan.limeobs.png"
"$IM" "$ICON_SRC" -resize 256x256 "$APPDIR/.DirIcon"

echo "=== 2. PyInstaller ile Binary ve Bağımlılıkların Derlenmesi ==="
"$PROJECT_DIR/venv/bin/pyinstaller" --noconfirm --clean "$PROJECT_DIR/limeobs.spec"

echo "=== 3. AppDir İçine Kopyalama ==="
cp -r dist/limeobs-bin/* "$APPDIR/usr/bin/"

# Masaüstü dosyası (AppImage root ve usr/share)
cat << 'DESKTOP' > "$APPDIR/limeobs.desktop"
[Desktop Entry]
Type=Application
Name=LimeOBS
GenericName=Öğrenci Bilgi Sistemi
Comment=Ödevler, sınavlar, ders programı ve yapay zekâ asistanı
Exec=limeobs-bin
Icon=limeobs
Categories=Education;
Terminal=false
StartupWMClass=com.kagan.limeobs
DESKTOP
cp "$APPDIR/limeobs.desktop" "$APPDIR/usr/share/applications/limeobs.desktop"
cp "$APPDIR/limeobs.desktop" "$APPDIR/usr/share/applications/com.kagan.limeobs.desktop"
cp "$PROJECT_DIR/packaging/linux/com.kagan.limeobs.metainfo.xml" "$APPDIR/usr/share/metainfo/"

# AppRun
cat << 'APPRUN' > "$APPDIR/AppRun"
#!/bin/bash
HERE="$(dirname "$(readlink -f "${0}")")"
export PATH="${HERE}/usr/bin:${PATH}"
export LD_LIBRARY_PATH="${HERE}/usr/lib:${HERE}/usr/bin:${LD_LIBRARY_PATH}"
export XDG_DATA_DIRS="${HERE}/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"

exec "${HERE}/usr/bin/limeobs-bin" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

echo "=== 4. AppImage Oluşturma ==="
ARCH=x86_64 "$APPIMAGETOOL" "$APPDIR" "$OUT_DIR/LimeOBS-x86_64.AppImage"

chmod +x "$OUT_DIR/LimeOBS-x86_64.AppImage"

# Yerel masaüstü entegrasyonu (menü, KRunner, ikonlar); CI'da kullanıcı klasörüne kurulum yapma
if [ -z "$CI" ]; then
    "$PROJECT_DIR/install_desktop.sh"
fi

echo "=== BAŞARILI: $OUT_DIR/LimeOBS-x86_64.AppImage oluşturuldu ==="
