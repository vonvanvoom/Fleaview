#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_SRC="$SCRIPT_DIR/dist/fleaview"
[ ! -f "$BIN_SRC" ] && BIN_SRC="$SCRIPT_DIR/fleaview"

echo "Installing system dependencies..."
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update -qq && sudo apt-get install -y -qq python3-venv python3-pip ffmpeg p7zip-full || true
elif command -v pacman >/dev/null 2>&1; then
    sudo pacman -S --needed --noconfirm python ffmpeg 7zip || true
elif command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y -q python3 python3-pip ffmpeg p7zip p7zip-plugins || true
fi

if [ ! -f "$BIN_SRC" ] || [ "$1" = "--rebuild" ]; then
    echo "Pre-compiled binary not found. Building Fleaview natively from source..."
    cd "$SCRIPT_DIR"
    VENV_DIR="$SCRIPT_DIR/.venv"
    [ -d "$HOME/Base/Base1/fvenv" ] && VENV_DIR="$HOME/Base/Base1/fvenv"

    if [ ! -d "$VENV_DIR" ]; then
        python3 -m venv "$VENV_DIR"
    fi

    source "$VENV_DIR/bin/activate"
    pip install --upgrade pip pyinstaller PySide6 pyvista pyvistaqt vtk pygments Pillow pymupdf python-docx openpyxl py7zr rarfile lxml send2trash trimesh numpy

    python3 -m PyInstaller --onefile --windowed --name fleaview \
      --icon=icon.png \
      --add-data "icon.png:." \
      --collect-all pyvista \
      --collect-all pyvistaqt \
      --collect-all vtk \
      --collect-all pygments \
      --hidden-import=PIL \
      --hidden-import=pymupdf \
      --hidden-import=docx \
      --hidden-import=openpyxl \
      --hidden-import=py7zr \
      --hidden-import=rarfile \
      --hidden-import=lxml \
      --hidden-import=send2trash \
      main.py

    BIN_SRC="$SCRIPT_DIR/dist/fleaview"
fi

mkdir -p "$HOME/.local/bin" "$HOME/.local/share/icons" "$HOME/.local/share/applications"
cp "$BIN_SRC" "$HOME/.local/bin/fleaview"
chmod +x "$HOME/.local/bin/fleaview"

if [ -f "$SCRIPT_DIR/icon.png" ]; then
    cp "$SCRIPT_DIR/icon.png" "$HOME/.local/share/icons/fleaview.png"
fi

cat << DESKTOP > "$HOME/.local/share/applications/fleaview.desktop"
[Desktop Entry]
Name=Fleaview
Comment=Fast Multi-Format File Manager & Inspector
Exec=$HOME/.local/bin/fleaview
Icon=fleaview
Terminal=false
Type=Application
Categories=Utility;FileManager;
DESKTOP

update-desktop-database "$HOME/.local/share/applications/" 2>/dev/null || true
echo "Fleaview installed successfully to $HOME/.local/bin/fleaview!"
