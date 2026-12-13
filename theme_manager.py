import json
import os
from PySide6.QtGui import QColor

CONFIG_DIR = os.path.expanduser("~/.config/fleaview")
THEME_FILE = os.path.join(CONFIG_DIR, "theme.json")

PRESETS = {
    "Dark (Catppuccin Mocha)": {
        "bg": "#1e1e2e",
        "panel": "#181825",
        "surface": "#11111b",
        "fg": "#cdd6f4",
        "accent": "#89b4fa",
        "border": "#313244",
    },
    "Light (Catppuccin Latte)": {
        "bg": "#eff1f5",
        "panel": "#e6e9ef",
        "surface": "#dce0e8",
        "fg": "#4c4f69",
        "accent": "#1e66f5",
        "border": "#bcc0cc",
    },
    "Nord (Cool Slate)": {
        "bg": "#2e3440",
        "panel": "#242933",
        "surface": "#1d212a",
        "fg": "#eceff4",
        "accent": "#88c0d0",
        "border": "#3b4252",
    },
    "Dracula": {
        "bg": "#282a36",
        "panel": "#21222c",
        "surface": "#191a21",
        "fg": "#f8f8f2",
        "accent": "#bd93f9",
        "border": "#44475a",
    },
}

def load_theme_config():
    if os.path.exists(THEME_FILE):
        try:
            with open(THEME_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"preset": "Dark (Catppuccin Mocha)", "custom_bg": None}

def save_theme_config(preset_name, custom_bg=None):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(THEME_FILE, "w", encoding="utf-8") as f:
        json.dump({"preset": preset_name, "custom_bg": custom_bg}, f, indent=2)

def build_stylesheet(preset_name="Dark (Catppuccin Mocha)", custom_bg=None):
    pal = dict(PRESETS.get(preset_name, PRESETS["Dark (Catppuccin Mocha)"]))
    if custom_bg:
        c = QColor(custom_bg)
        if c.isValid():
            pal["bg"] = c.name()
            pal["panel"] = c.darker(112).name() if c.lightness() > 45 else c.lighter(118).name()
            pal["surface"] = c.darker(122).name() if c.lightness() > 45 else c.darker(115).name()
            pal["fg"] = "#1e1e2e" if c.lightness() > 140 else "#f2f4f8"

    return f"""
        QMainWindow, QWidget, QDialog {{
            background-color: {pal['bg']};
            color: {pal['fg']};
        }}
        QTreeView, QListView, QListWidget, QTableView, QPlainTextEdit, QTextEdit, QScrollArea, QGraphicsView {{
            background-color: {pal['surface']};
            color: {pal['fg']};
            border: 1px solid {pal['border']};
            selection-background-color: {pal['accent']};
            selection-color: #11111b;
        }}
        QHeaderView::section, QMenuBar, QMenu, QToolBar {{
            background-color: {pal['panel']};
            color: {pal['fg']};
            border: 1px solid {pal['border']};
        }}
        QMenu::item:selected {{
            background-color: {pal['accent']};
            color: #11111b;
        }}
        QPushButton, QLineEdit, QSpinBox, QComboBox {{
            background-color: {pal['panel']};
            color: {pal['fg']};
            border: 1px solid {pal['border']};
            padding: 4px 8px;
            border-radius: 4px;
        }}
        QPushButton:hover {{
            border: 1px solid {pal['accent']};
        }}
        QPushButton:checked {{
            background-color: {pal['accent']};
            color: #11111b;
            font-weight: bold;
        }}
        QTabBar::tab {{
            background-color: {pal['panel']};
            color: {pal['fg']};
            padding: 5px 12px;
            border: 1px solid {pal['border']};
        }}
        QTabBar::tab:selected {{
            background-color: {pal['bg']};
            border-bottom: 2px solid {pal['accent']};
        }}
    """
