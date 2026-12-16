import json
import os
import stat
import subprocess
import sys
import tempfile
import urllib.request
from packaging.version import Version
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QMessageBox, QProgressDialog
)
from about import APP_VERSION, get_app_version

GITHUB_REPO = "vonvanvoom/Fleaview"
LATEST_RELEASE_API = f"https://github.com{GITHUB_REPO}/releases/latest"
RAW_README_URL = f"https://githubusercontent.com{GITHUB_REPO}/main/README.md"
STATE_FILE = os.path.expanduser("~/.config/fleaview/last_version.json")


def resource_path(rel_path):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)


def find_repo_dir():
    if os.environ.get("APPIMAGE"):
        return None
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
    current_ver = get_app_version()
    last_ver = None
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                last_ver = json.load(f).get("version")
        except Exception:
            pass

    if last_ver != current_ver:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"version": current_ver}, f)
        if last_ver is not None:
            dlg = WhatsNewSplashDialog(current_ver, parent)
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
                    return self._extract_whats_new(f.read())
            except Exception:
                pass
        try:
            req = urllib.request.Request(RAW_README_URL, headers={"User-Agent": "Fleaview-Updater"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                return self._extract_whats_new(resp.read().decode("utf-8"))
        except Exception:
            pass
        return f"Fleaview has been updated to v{get_app_version()} with the latest features and fixes."

    @staticmethod
    def _extract_whats_new(text: str) -> str:
        idx = text.find("## What's New")
        if idx != -1:
            chunk = text[idx:idx + 1200]
            end = chunk.find("\n---")
            return chunk[:end].strip() if end != -1 else chunk.strip()
        return f"Fleaview has been updated to v{get_app_version()} with the latest features and fixes."


class UpdateCheckWorker(QThread):
    finished_check = Signal(bool, str, str, str)

    def run(self):
        current_ver = get_app_version()
        appimage_path = os.environ.get("APPIMAGE")

        # Mode A: AppImage -> Public GitHub Releases API (No Git/account required)
        if appimage_path:
            try:
                req = urllib.request.Request(
                    LATEST_RELEASE_API,
                    headers={"User-Agent": f"Fleaview/{current_ver}"},
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))

                latest_ver = data["tag_name"].lstrip("v")
                if Version(latest_ver) <= Version(current_ver):
                    self.finished_check.emit(False, current_ver, "", "")
                    return

                for asset in data.get("assets", []):
                    if asset["name"].endswith(".AppImage"):
                        summary = (
                            f"A new version (v{latest_ver}) is available on GitHub!\n\n"
                            f"Current Version: v{current_ver}\n\n"
                            "Would you like to download and restart Fleaview now?"
                        )
                        self.finished_check.emit(True, summary, asset["browser_download_url"], "")
                        return

                self.finished_check.emit(
                    False, current_ver, "",
                    f"Release v{latest_ver} was found, but no .AppImage file is attached yet."
                )
            except Exception as e:
                self.finished_check.emit(False, current_ver, "", f"Could not check GitHub releases:\n{e}")
            return

        # Mode B: Dev Git Repo (~/Base/Base1/Fleaview)
        repo = find_repo_dir()
        if not repo:
            self.finished_check.emit(
                False, current_ver, "",
                "Running outside an AppImage and no local Git repository was found.\n"
                "Please use the Fleaview AppImage for automatic updates."
            )
            return

        try:
            subprocess.run(
                ["git", "-C", repo, "fetch", "origin", "main", "--tags"],
                check=True, capture_output=True, text=True
            )
            status = subprocess.run(
                ["git", "-C", repo, "rev-list", "--count", "HEAD..origin/main"],
                check=True, capture_output=True, text=True
            )
            behind = int(status.stdout.strip() or "0")
            if behind == 0:
                self.finished_check.emit(False, current_ver, "", "")
                return

            noun = "update is" if behind == 1 else "updates are"
            summary = (
                f"{behind} new {noun} available on GitHub!\n\n"
                f"Current Version: v{current_ver}\n\n"
                "Would you like to download and restart Fleaview now?"
            )
            self.finished_check.emit(True, summary, "git", "")
        except subprocess.CalledProcessError as e:
            err = e.stderr.strip() or e.stdout.strip() or str(e)
            self.finished_check.emit(False, current_ver, "", f"Git check failed:\n{err}")
        except Exception as e:
            self.finished_check.emit(False, current_ver, "", str(e))


class UpdateInstallWorker(QThread):
    progress = Signal(int)
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, target: str, repo_dir: str | None = None):
        super().__init__()
        self.target = target
        self.repo_dir = repo_dir

    def run(self):
        try:
            # Mode A: AppImage atomic binary replacement
            if self.target != "git":
                appimage_path = os.environ["APPIMAGE"]
                target_dir = os.path.dirname(appimage_path)
                fd, tmp_path = tempfile.mkstemp(dir=target_dir, prefix=".Fleaview_update_")
                os.close(fd)

                try:
                    req = urllib.request.Request(
                        self.target,
                        headers={"User-Agent": "Fleaview-Updater"},
                    )
                    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp_path, "wb") as out:
                        total = int(resp.headers.get("Content-Length", 0))
                        downloaded = 0
                        while True:
                            chunk = resp.read(65536)
                            if not chunk:
                                break
                            out.write(chunk)
                            downloaded += len(chunk)
                            if total > 0:
                                self.progress.emit(int((downloaded / total) * 100))

                    st = os.stat(appimage_path).st_mode
                    os.chmod(tmp_path, st | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    os.replace(tmp_path, appimage_path)
                except Exception:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                    raise

                self.finished_ok.emit(appimage_path)
                return

            # Mode B: Clean Dev Git Update (Fixes exit code 128)
            subprocess.run(
                ["git", "-C", self.repo_dir, "fetch", "origin", "main", "--tags"],
                check=True, capture_output=True, text=True
            )
            subprocess.run(
                ["git", "-C", self.repo_dir, "reset", "--hard", "origin/main"],
                check=True, capture_output=True, text=True
            )
            if getattr(sys, "frozen", False):
                subprocess.run(
                    ["bash", os.path.join(self.repo_dir, "install.sh"), "--rebuild"],
                    check=True, capture_output=True, text=True
                )
            self.finished_ok.emit("git")

        except subprocess.CalledProcessError as e:
            err = e.stderr.strip() or e.stdout.strip() or str(e)
            self.failed.emit(f"Git error:\n{err}")
        except Exception as e:
            self.failed.emit(str(e))


def run_update_flow(parent=None):
    checker = UpdateCheckWorker()
    if parent is not None:
        parent._update_checker = checker

    def on_checked(has_update: bool, info: str, target: str, err: str):
        if err:
            QMessageBox.warning(parent, "Update Check Failed", err)
            return

        if not has_update:
            QMessageBox.information(
                parent, "Up to Date",
                f"Fleaview v{info} is already up to date with GitHub!"
            )
            return

        reply = QMessageBox.question(
            parent, "Update Available",
            info,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
        )
        if reply != QMessageBox.Yes:
            return

        is_appimage = (target != "git")
        prog = QProgressDialog(
            "Downloading Fleaview AppImage update..." if is_appimage else "Updating Fleaview from GitHub...",
            None, 0, 100 if is_appimage else 0, parent
        )
        prog.setWindowTitle("Updating Fleaview")
        prog.setWindowModality(Qt.WindowModal)
        prog.setCancelButton(None)
        prog.show()

        repo = find_repo_dir()
        worker = UpdateInstallWorker(target, repo)
        if parent is not None:
            parent._update_worker = worker
            parent._update_prog = prog

        worker.progress.connect(prog.setValue)

        def on_done(result: str):
            prog.close()
            if os.path.exists(STATE_FILE):
                os.remove(STATE_FILE)
            if result != "git":
                os.execv(result, [result] + sys.argv[1:])
            else:
                exe = sys.executable
                args = [] if getattr(sys, "frozen", False) else [os.path.join(repo, "main.py")]
                os.execv(exe, [exe] + args)

        def on_err(error_msg: str):
            prog.close()
            QMessageBox.critical(parent, "Update Error", f"Update failed:\n{error_msg}")

        worker.finished_ok.connect(on_done)
        worker.failed.connect(on_err)
        worker.start()

    checker.finished_check.connect(on_checked)
    checker.start()
