"""
about_dialog.py — versioned About dialog shared by the three applications.

The canonical copy is synchronized by the professional workspace manifest;
project name, version, capabilities, and repository URL are explicit arguments.

    from about_dialog import AboutDialog, about_button

    btn = about_button(self, "MBCT Brain Viewer")   # ready-made header button
    # or
    AboutDialog(self, "MBCT Brain Viewer").exec()
"""

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QFrame, QWidget)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPixmap, QDesktopServices
from PyQt6.QtCore import QUrl

AUTHOR = "Benjamin Klugah-Brown"
EMAIL = "bklugah@gmail.com"
GITHUB = "https://github.com/bklugah/MBCT"
VERSION = "1.0.0"


def _theme():
    """Colours for the active theme, falling back to the dark palette."""
    try:
        import theme_manager as tm
        dark = (tm.CURRENT == 'dark')
    except Exception:
        dark = True
    if dark:
        return dict(bg="#16171f", card="#1e2029", text="#e6e9ef",
                    sub="#aeb8c6", accent="#60a5fa", border="rgba(255,255,255,0.08)")
    return dict(bg="#f6f8fa", card="#ffffff", text="#14203a",
                sub="#4a5568", accent="#2563eb", border="rgba(0,0,0,0.10)")


class AboutDialog(QDialog):
    """A small, styled About window naming the author and linking to the repo."""

    def __init__(self, parent=None, app_name="MBCT",
                 subtitle="Multimodal Brain Network Characterization Tool",
                 version=VERSION, capabilities_text=None, repository_url=None):
        super().__init__(parent)
        c = _theme()
        self.repository_url = repository_url or GITHUB
        self.setWindowTitle(f"About {app_name}")
        self.setMinimumWidth(430)
        self.setStyleSheet(f"QDialog {{ background:{c['bg']}; }}")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        card = QFrame()
        card.setStyleSheet(
            f"QFrame {{ background:{c['card']}; border:0.5px solid {c['border']};"
            f" border-radius:12px; }}")
        v = QVBoxLayout(card)
        v.setContentsMargins(28, 26, 28, 22)
        v.setSpacing(4)

        # logo, if one is available for the current theme
        try:
            import theme_manager as tm
            logo_path = tm.logo_for_theme(tm.CURRENT, variant='small')
            if logo_path:
                pm = QPixmap(str(logo_path))
                if not pm.isNull():
                    lab = QLabel()
                    lab.setPixmap(pm.scaledToHeight(
                        56, Qt.TransformationMode.SmoothTransformation))
                    lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    v.addWidget(lab)
                    v.addSpacing(10)
        except Exception:
            pass

        title = QLabel(app_name)
        title.setFont(QFont("Segoe UI", 19, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"color:{c['text']}; background:transparent;")
        v.addWidget(title)

        sub = QLabel(subtitle)
        sub.setFont(QFont("Segoe UI", 10))
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color:{c['sub']}; background:transparent;")
        v.addWidget(sub)

        ver = QLabel(f"Version {version}")
        ver.setFont(QFont("Segoe UI", 9))
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver.setStyleSheet(f"color:{c['sub']}; background:transparent;")
        v.addWidget(ver)

        capabilities = QLabel(capabilities_text or (
            "Network correspondence, functional decoding, PET and AHBA annotation, "
            "spatial-null inference, and structured results export.\n"
            "Outputs support spatial comparison and hypothesis generation—not causal "
            "or patient-specific molecular inference."
        ))
        capabilities.setFont(QFont("Segoe UI", 9))
        capabilities.setAlignment(Qt.AlignmentFlag.AlignCenter)
        capabilities.setWordWrap(True)
        capabilities.setStyleSheet(f"color:{c['sub']}; background:transparent;")
        v.addWidget(capabilities)

        v.addSpacing(16)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"background:{c['border']}; max-height:1px; border:none;")
        v.addWidget(line)
        v.addSpacing(16)

        dev = QLabel("Developed by")
        dev.setFont(QFont("Segoe UI", 9))
        dev.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dev.setStyleSheet(
            f"color:{c['accent']}; background:transparent; letter-spacing:1.5px;")
        v.addWidget(dev)

        name = QLabel(AUTHOR)
        name.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet(f"color:{c['text']}; background:transparent;")
        v.addWidget(name)

        v.addSpacing(10)

        # email and repository, both clickable
        links = QLabel(
            f'<div style="text-align:center; line-height:180%;">'
            f'<a href="mailto:{EMAIL}" style="color:{c["accent"]}; '
            f'text-decoration:none;">{EMAIL}</a><br>'
            f'<a href="{self.repository_url}" style="color:{c["accent"]}; '
            f'text-decoration:none;">{self.repository_url}</a>'
            f'</div>')
        links.setFont(QFont("Segoe UI", 10))
        links.setAlignment(Qt.AlignmentFlag.AlignCenter)
        links.setOpenExternalLinks(True)
        links.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction)
        links.setStyleSheet("background:transparent;")
        v.addWidget(links)

        v.addSpacing(18)

        row = QHBoxLayout()
        row.addStretch()
        repo_btn = QPushButton("Open repository")
        repo_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        repo_btn.setStyleSheet(
            f"QPushButton {{ background:{c['accent']}; color:#ffffff; border:none;"
            f" padding:9px 20px; border-radius:8px; font-weight:500; }}"
            f"QPushButton:hover {{ background:#4b8ef8; }}")
        repo_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(self.repository_url)))
        row.addWidget(repo_btn)

        close_btn = QPushButton("Close")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(
            f"QPushButton {{ background:transparent; color:{c['sub']};"
            f" border:0.5px solid {c['border']}; padding:9px 20px;"
            f" border-radius:8px; }}")
        close_btn.clicked.connect(self.accept)
        row.addWidget(close_btn)
        row.addStretch()
        v.addLayout(row)

        v.addSpacing(12)
        lic = QLabel("Released under the GNU General Public License v3.0")
        lic.setFont(QFont("Segoe UI", 8))
        lic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lic.setStyleSheet(f"color:{c['sub']}; background:transparent;")
        v.addWidget(lic)

        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(14, 14, 14, 14)
        wl.addWidget(card)
        root.addWidget(wrap)


def about_button(parent, app_name, subtitle=None, **dialog_kwargs):
    """A ready-styled 'About' button that opens the dialog."""
    c = _theme()
    btn = QPushButton("About")
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setToolTip(f"About {app_name} — author and repository")
    btn.setStyleSheet(
        f"QPushButton {{ background:transparent; color:{c['accent']};"
        f" border:0.5px solid {c['border']}; border-radius:14px;"
        f" padding:5px 16px; font-weight:500; }}"
        f"QPushButton:hover {{ background:{c['card']}; }}")
    kwargs = dict(dialog_kwargs)
    if subtitle:
        kwargs["subtitle"] = subtitle
    btn.clicked.connect(
        lambda: AboutDialog(parent, app_name, **kwargs).exec())
    return btn
