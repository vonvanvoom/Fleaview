#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "1. Building standalone PyInstaller binary..."
pyinstaller --clean -y fleaview.spec

echo "2. Preparing AppDir..."
rm -rf AppDir
mkdir -p AppDir/usr/bin AppDir/usr/share/icons/hicolor/256x256/apps

cp dist/fleaview AppDir/usr/bin/fleaview
chmod +x AppDir/usr/bin/fleaview
cp icon.png AppDir/fleaview.png
cp icon.png AppDir/usr/share/icons/hicolor/256x256/apps/fleaview.png

printf '[Desktop Entry]\nType=Application\nName=Fleaview\nComment=Keyboard-first file manager for Linux\nExec=fleaview\nIcon=fleaview\nCategories=System;FileManager;Utility;\nTerminal=false\n' > AppDir/fleaview.desktop

printf '#!/usr/bin/env bash\nHERE="$(dirname "$(readlink -f "${0}")")"\nexec "${HERE}/usr/bin/fleaview" "$@"\n' > AppDir/AppRun
chmod +x AppDir/AppRun

echo "3. Downloading appimagetool if needed..."
if [ ! -f ./appimagetool-x86_64.AppImage ]; then
    wget -q "https://github.com"
    chmod +x ./appimagetool-x86_64.AppImage
fi

echo "4. Packaging Fleaview-x86_64.AppImage..."
ARCH=x86_64 ./appimagetool-x86_64.AppImage --appimage-extract-and-run AppDir dist/Fleaview-x86_64.AppImage

echo "Done! Output: dist/Fleaview-x86_64.AppImage"
