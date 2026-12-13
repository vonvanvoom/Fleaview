#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_SRC="$SCRIPT_DIR/dist/fleaview"
[ ! -f "$BIN_SRC" ] && BIN_SRC="$SCRIPT_DIR/fleaview"

if [ ! -f "$BIN_SRC" ]; then
    echo "Error: Could not find compiled 'fleaview' binary in $SCRIPT_DIR or $SCRIPT_DIR/dist/"
    exit 1
fi

echo "Installing optional system dependencies (ffmpeg, 7z)..."
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg p7zip-full || true
elif command -v pacman >/dev/null 2>&1; then
    sudo pacman -S --needed --noconfirm ffmpeg 7zip || true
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
