import json
import os
import subprocess
import sys
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QMessageBox, QProgressDialog
)
from about import APP_VERSION

def resource_path(rel_path):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)

STATE_FILE = os.path.expanduser("~/.config/fleaview/last_version.json")

def find_repo_dir():
    candidates = [
        os.path.dirname(os.path.abspath(__file__)),
        os.path.expanduser("~/Base/Base1/Fleaview"),
        os.path.expanduser("~/Fleaview"),
    ]
    for c in candidates:
        if os.path.isdir(os.path.join(c, ".git")):
            return c
    return None

def check_and_show_whats_new(parent=None):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    last_ver = None
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                last_ver = json.load(f).get("version")
        except Exception:
            pass

    if last_ver != APP_VERSION:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"version": APP_VERSION}, f)
        if last_ver is not None:
            dlg = WhatsNewSplashDialog(APP_VERSION, parent)
            dlg.exec()

class WhatsNewSplashDialog(QDialog):
    def __init__(self, version, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Fleaview Updated — v{version}")
        self.setMinimumSize(460, 320)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        top = QHBoxLayout()
        icon_lbl = QLabel()
        pix = QPixmap(resource_path("icon.png"))
        if not pix.isNull():
            icon_lbl.setPixmap(pix.scaled(56, 56, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top.addWidget(icon_lbl)

        title_lbl = QLabel(f"New Updates Installed!\nFleaview v{version}")
        title_lbl.setFont(QFont("Sans", 13, QFont.Bold))
        top.addWidget(title_lbl, 1)
        layout.addLayout(top)

        notes = QTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText(self._load_latest_notes())
        layout.addWidget(notes)

        ok_btn = QPushButton("Awesome, Let's Go!")
        ok_btn.clicked.connect(self.accept)
        layout.addWidget(ok_btn, alignment=Qt.AlignRight)

    def _load_latest_notes(self):
        repo = find_repo_dir()
        if repo and os.path.exists(os.path.join(repo, "README.md")):
            try:
                with open(os.path.join(repo, "README.md"), "r", encoding="utf-8") as f:
                    text = f.read()
                idx = text.find("## What's New")
                if idx != -1:
                    chunk = text[idx:idx + 1200]
                    end = chunk.find("\n---")
                    return chunk[:end].strip() if end != -1 else chunk.strip()
            except Exception:
                pass
        return f"Fleaview has been updated to v{APP_VERSION} with the latest features and fixes."

class UpdateWorker(QThread):
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, repo_dir):
        super().__init__()
        self.repo_dir = repo_dir

    def run(self):
        try:
            subprocess.run(["git", "-C", self.repo_dir, "pull"], check=True, capture_output=True, text=True)
            if getattr(sys, "frozen", False):
                subprocess.run(["bash", os.path.join(self.repo_dir, "install.sh"), "--rebuild"], check=True)
            self.finished_ok.emit("Update complete!")
        except Exception as e:
            self.failed.emit(str(e))

def run_update_flow(parent=None):
    repo = find_repo_dir()
    if not repo:
        QMessageBox.warning(
            parent, "Update Fleaview",
            "Could not locate local Fleaview git repository (~/Fleaview or ~/Base/Base1/Fleaview).\n\n"
            "Clone the repository first to enable 1-click updates."
        )
        return

    try:
        subprocess.run(["git", "-C", self.repo_dir if False else repo, "fetch"], check=True, capture_output=True, text=True)
        status = subprocess.run(
            ["git", "-C", repo, "rev-list", "--count", "HEAD..@{u}"],
            capture_output=True, text=True
        )
        behind = int(status.stdout.strip() or "0")
    except Exception as e:
        QMessageBox.warning(parent, "Update Check Failed", f"Could not check GitHub for updates:\n{e}")
        return

    if behind == 0:
        QMessageBox.information(
            parent, "Up to Date",
            f"Fleaview v{APP_VERSION} is already up to date with GitHub!"
        )
        return

    reply = QMessageBox.question(
        parent, "Update Available",
        f"There are {behind} new update(s) available on GitHub!\n\n"
        f"Current Version: v{APP_VERSION}\n\n"
        "Would you like to download, rebuild, and restart Fleaview now?",
        QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
    )
    if reply != QMessageBox.Yes:
        return

    prog = QProgressDialog("Downloading updates & rebuilding Fleaview...", None, 0, 0, parent)
    prog.setWindowTitle("Updating Fleaview")
    prog.setWindowModality(Qt.WindowModal)
    prog.setCancelButton(None)
    prog.show()

    worker = UpdateWorker(repo)
    parent._update_worker = worker
    parent._update_prog = prog

    def on_done(_msg):
        prog.close()
        # Force splash screen on next startup even if version string stayed identical
        if os.path.exists(STATE_FILE):
            os.remove(STATE_FILE)
        exe = sys.executable if getattr(sys, "frozen", False) else sys.executable
        args = [] if getattr(sys, "frozen", False) else [os.path.join(repo, "main.py")]
        os.execv(exe, [exe] + args)

    def on_err(err):
        prog.close()
        QMessageBox.critical(parent, "Update Error", f"Update failed:\n{err}")

    worker.finished_ok.connect(on_done)
    worker.failed.connect(on_err)
    worker.start()
