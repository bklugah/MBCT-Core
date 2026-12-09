"""Professional Home/Landing tab with animations, walkthrough, and quick start."""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget,
    QFrame, QScrollArea, QProgressBar
)
from PyQt6.QtGui import QFont, QColor, QPixmap
from PyQt6.QtCore import Qt, QSize, QTimer, QRect, QPoint, pyqtProperty, QVariantAnimation, QPropertyAnimation, QEasingCurve
from pathlib import Path


class AnimatedLabel(QLabel):
    """Label that fades in smoothly."""
    
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setOpacity(0)
        
    def setOpacity(self, opacity):
        """Set opacity value (0.0 to 1.0)."""
        self.opacity = opacity
        self.update()
        
    def paintEvent(self, event):
        """Paint with opacity."""
        from PyQt6.QtGui import QPainter
        painter = QPainter(self)
        painter.setOpacity(self.opacity)
        super().paintEvent(event)
        painter.end()
    
    def animate_in(self, duration=500):
        """Fade in animation."""
        anim = QVariantAnimation(self)
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        anim.valueChanged.connect(self.setOpacity)
        anim.start()
        return anim


class WelcomeTab(QWidget):
    """Polished welcome / landing screen."""

    def __init__(self):
        super().__init__()
        self.init_ui()
        self.start_animations()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Theme-aware hero surface (matches the app's light/dark palette)
        try:
            import theme_manager as _tm
            dark = (_tm.CURRENT == 'dark')
        except Exception:
            dark = True
        if dark:
            hero_bg = "#16171f"; badge_c = "#60a5fa"; title_c = "#f0f3f8"
            abbr_c = "#3b82f6"; sub_c = "#aeb8c6"; hint_c = "#8b95a5"
        else:
            hero_bg = "#f6f8fa"; badge_c = "#2563eb"; title_c = "#14203a"
            abbr_c = "#2563eb"; sub_c = "#4a5568"; hint_c = "#6a7686"

        bg = QFrame()
        bg.setObjectName("welcomeHero")
        bg.setStyleSheet(f"#welcomeHero {{ background:{hero_bg}; }}")
        outer = QVBoxLayout(bg)
        outer.setContentsMargins(56, 0, 56, 0)
        outer.setSpacing(0)

        # ---- top row: a logo in each upper corner ----
        top_row = QHBoxLayout()
        self.logo_left = QLabel()
        self.logo_right = QLabel()
        for lab, align in ((self.logo_left, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop),
                           (self.logo_right, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)):
            lab.setAlignment(align)
        self._load_corner_logos()
        top_row.addWidget(self.logo_left, 0, Qt.AlignmentFlag.AlignTop)
        top_row.addStretch(1)
        top_row.addWidget(self.logo_right, 0, Qt.AlignmentFlag.AlignTop)
        outer.addLayout(top_row)

        outer.addStretch(1)

        # ---- hero block (enlarged, unified font) ----
        self.badge = AnimatedLabel("MULTIMODAL NEUROIMAGING ANALYTICS")
        self.badge.setFont(QFont("Segoe UI", 12, QFont.Weight.Medium))
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.setStyleSheet(f"color:{badge_c}; letter-spacing:5px;")
        outer.addWidget(self.badge)

        outer.addSpacing(18)

        self.title = AnimatedLabel("Multimodal Brain Network\nCharacterization Toolbox")
        self.title.setFont(QFont("Segoe UI", 46, QFont.Weight.Bold))
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet(f"color:{title_c};")
        outer.addWidget(self.title)

        self.abbr = AnimatedLabel("— MBCT —")
        self.abbr.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.abbr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.abbr.setStyleSheet(f"color:{abbr_c}; letter-spacing:7px;")
        outer.addWidget(self.abbr)

        outer.addSpacing(14)

        self.subtitle = AnimatedLabel(
            "Integrating functional, molecular, and transcriptomic brain architectures")
        self.subtitle.setFont(QFont("Segoe UI", 17))
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle.setStyleSheet(f"color:{sub_c};")
        outer.addWidget(self.subtitle)

        outer.addSpacing(42)

        # ---- feature row ----
        row = QHBoxLayout()
        row.setSpacing(22)
        row.addStretch()
        features = [
            ("🧠", "Functional", "Network correspondence\n& meta-analytic decoding", "#3b82f6"),
            ("⚛",  "Molecular",  "PET receptor density\nmapping (neuromaps)", "#c084fc"),
            ("🧬", "Transcriptomic", "Gene expression\nprofiles (AHBA)", "#34d399"),
            ("🔀", "Convergence", "Cross-modal\nassociation analysis", "#f0a93b"),
        ]
        self.feature_cards = []
        for icon, title, desc, color in features:
            c = self._create_feature_card(icon, title, desc, color, dark)
            self.feature_cards.append(c)
            row.addWidget(c)
        row.addStretch()
        outer.addLayout(row)

        outer.addSpacing(36)

        self.hint = AnimatedLabel(
            "Open the  Analysis  tab to begin, or visit  Help → Manual  for a full walkthrough.")
        self.hint.setFont(QFont("Segoe UI", 13))
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.setStyleSheet(f"color:{hint_c};")
        outer.addWidget(self.hint)

        outer.addStretch(2)
        layout.addWidget(bg)

    def _load_corner_logos(self):
        """Place logo1 in the two upper corners of the welcome page."""
        try:
            import theme_manager as _tm
            path = _tm.asset_path('logo1_small.png')
        except Exception:
            path = None
        if not path:
            return
        pix = QPixmap(path)
        if pix.isNull():
            return
        scaled = pix.scaledToHeight(96, Qt.TransformationMode.SmoothTransformation)
        self.logo_left.setPixmap(scaled)
        self.logo_right.setPixmap(scaled)

    def _create_feature_card(self, icon, title, desc, color, dark=True):
        card = QFrame()
        if dark:
            card_bg = "#1e2029"; card_border = "rgba(255,255,255,0.08)"; desc_c = "#aeb8c6"
        else:
            card_bg = "#ffffff"; card_border = "rgba(0,0,0,0.10)"; desc_c = "#4a5568"
        card.setStyleSheet(
            "QFrame { background-color:%s; border:0.5px solid %s;"
            " border-radius:12px; }"
            "QFrame:hover { border:1px solid %s; }" % (card_bg, card_border, color)
        )
        card.setFixedSize(210, 190)
        v = QVBoxLayout(card)
        v.setContentsMargins(18, 20, 18, 20)
        v.setSpacing(10)

        ic = QLabel(icon)
        ic.setFont(QFont("Segoe UI", 44))
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ic.setStyleSheet(f"color:{color};")
        v.addWidget(ic)

        t = QLabel(title)
        t.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t.setStyleSheet(f"color:{color};")
        v.addWidget(t)

        d = QLabel(desc)
        d.setFont(QFont("Segoe UI", 10))
        d.setAlignment(Qt.AlignmentFlag.AlignCenter)
        d.setStyleSheet(f"color:{desc_c};")
        d.setWordWrap(True)
        v.addWidget(d)
        return card

    def start_animations(self):
        # Parent-owned timers are destroyed with this tab. Bare singleShot
        # lambdas can otherwise run after a quickly closed window has deleted
        # its QLabel C++ objects.
        self._animation_timers = []
        self._schedule_animation(120, lambda: self.badge.animate_in(500))
        self._schedule_animation(260, lambda: self.title.animate_in(650))
        self._schedule_animation(520, lambda: self.abbr.animate_in(500))
        self._schedule_animation(680, lambda: self.subtitle.animate_in(600))
        self._schedule_animation(1500, lambda: self.hint.animate_in(700))
        for i, card in enumerate(self.feature_cards):
            self._schedule_animation(
                900 + i * 160, lambda c=card: self._animate_card(c))

    def _schedule_animation(self, delay, callback):
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(callback)
        self._animation_timers.append(timer)
        timer.start(delay)

    def _animate_card(self, card):
        anim = QPropertyAnimation(card, b"geometry")
        anim.setDuration(480)
        g = card.geometry()
        anim.setStartValue(QRect(g.x(), g.y() + 26, g.width(), g.height()))
        anim.setEndValue(g)
        anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        anim.start()
        self._last_anim = anim  # keep ref so it isn't GC'd


class FeaturesTab(QWidget):
    """Professional features tab with cards."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # Title
        title = QLabel("Key Features")
        title.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        title.setStyleSheet("color: #38b6ff;")
        layout.addWidget(title)
        
        # Scroll area for features grid
        scroll = QScrollArea()
        scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        scroll.setWidgetResizable(True)
        
        features_widget = QWidget()
        features_layout = QVBoxLayout(features_widget)
        features_layout.setSpacing(15)
        
        # Feature data: (emoji, title, description, color)
        features = [
            ("🧠", "Network Correspondence",
             "Quantify correspondence with established functional networks using the CBIG Network "
             "Correspondence Toolbox. Review the returned overlap metric, NCT spin-test p when available, "
             "and single-run BH-FDR q without imputing missing inference",
             "#38b6ff"),
            ("📊", "Functional Decoding (Neurosynth)",
             "Decode network footprints against the local Neurosynth corpus and inspect numerical term "
             "associations with their stated correction family",
             "#4ade80"),
            ("⚛", "PET Receptor/Transporter Mapping",
             "Compare network, map, and overlap profiles with 12 curated receptor/transporter systems "
             "using neuromaps reference maps and spatially constrained surrogates",
             "#c084fc"),
            ("🧬", "Receptor-Gene Expression",
             "Compare profiles with AHBA receptor-gene expression processed through abagen. Direct "
             "regeneration uses bidirectional hemisphere mirroring by default",
             "#34d399"),
            ("🔬", "Direct Annotation & Diagnostics",
             "Optionally compute map-/overlap-level PET and AHBA profiles, occupied-unit counts, "
             "sparse-overlap warnings, profile agreement, and same-sign nominal recovery",
             "#f0a93b"),
            ("📍", "Interactive Results & Anatomy",
             "Select networks, inspect ranked overlaps and brain views, drag the crosshair, and read "
             "Harvard-Oxford and Brodmann labels at the current location",
             "#ff922b"),
            ("💾", "Structured Export",
             "Export correspondence and annotation tables as CSV with JSON provenance, save figures as "
             "PNG/TIF/JPEG, export significant-network NIfTI masks when an atlas volume is available, "
             "and save/reload analysis sessions",
             "#51cf66"),
            ("🌗", "Light & Dark Themes",
             "Switch between the existing light and dark themes at any time; the app icon and plots "
             "follow the active theme",
             "#60a5fa"),
        ]
        if 'core' != 'core':
            features[6:6] = [
                ("🎯", "Interactive Brain Viewer",
                 "Use single, triplanar and glass-brain views with a draggable crosshair, MNI entry, "
                 "live thresholding, and a rotatable 3D surface",
                 "#ffd43b"),
                ("🔧", "Utilities Toolbox",
                 "Convert spaces, threshold/binarize maps, build ROIs and extract signal, combine maps, "
                 "and use Term→Map, Coordinate→Terms, and MACM tools",
                 "#a78bfa"),
            ]
        
        for emoji, title, desc, color in features:
            card = self._create_feature_card(emoji, title, desc, color)
            features_layout.addWidget(card)
        
        features_layout.addStretch()
        scroll.setWidget(features_widget)
        layout.addWidget(scroll)
        
        self.setLayout(layout)
    
    def _create_feature_card(self, emoji, title, desc, color):
        """Create a professional feature card."""
        card = QFrame()
        card.setStyleSheet(
            f"QFrame {{ "
            f"background-color: #1a2a3a; "
            f"border-left: 4px solid {color}; "
            f"border-radius: 4px; "
            f"padding: 5px; "
            f"}}"
        )
        card.setMinimumHeight(100)
        
        layout = QHBoxLayout(card)
        layout.setContentsMargins(20, 15, 20, 15)
        layout.setSpacing(20)
        
        # Icon
        icon_label = QLabel(emoji)
        icon_label.setFont(QFont("Segoe UI", 32))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        icon_label.setFixedSize(50, 50)
        layout.addWidget(icon_label)
        
        # Text area
        text_layout = QVBoxLayout()
        text_layout.setSpacing(8)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title_label.setStyleSheet(f"color: {color};")
        text_layout.addWidget(title_label)
        
        desc_label = QLabel(desc)
        desc_label.setFont(QFont("Segoe UI", 10))
        desc_label.setStyleSheet("color: #a0b8d4;")
        desc_label.setWordWrap(True)
        text_layout.addWidget(desc_label)
        
        layout.addLayout(text_layout, 1)
        return card


class WalkthroughTab(QWidget):
    """Professional interactive walkthrough with navigation."""
    
    def __init__(self):
        super().__init__()
        self.current_step = 0
        self.steps = [
            {
                "title": "Step 1: Load Your Map (Analysis)",
                "description": "Bring a statistical or parcellation map into the analysis pipeline",
                "details": [
                    "• Open the Analysis tab and click 'Browse…' to pick a NIfTI (.nii/.nii.gz)",
                    "• The app detects the brain space; choose the matching space",
                    "  (FSLMNI2mm, fs_LR_32k, or fsaverage6)",
                    "• Pick an atlas via Space → Author → Atlas, then set Data Type",
                    "  (Metric, Hard, or Soft) and any threshold",
                ],
                "icon": "📁"
            },
            {
                "title": "Step 2: Run the Correspondence Analysis",
                "description": "Quantify how your map overlaps established networks",
                "details": [
                    "• Set the nominal/FDR alpha; NCT rotations are controlled by the installed CBIG configuration",
                    "• The overlap metric is returned by CBIG rather than selected in this panel",
                    "• Optionally enable map-/overlap-level PET and AHBA annotation",
                    "• Click 'Run Analysis'; elapsed time and stage messages report progress",
                    "• Direct annotation can be lengthy, especially while first-use caches are generated",
                    "• Results open automatically when the run completes",
                ],
                "icon": "🔬"
            },
            {
                "title": "Step 3: Explore Networks (Results)",
                "description": "Inspect each network's overlap, location and properties",
                "details": [
                    "• Click any network in the table to select it",
                    "• The brain map highlights it; the bar chart ranks overlaps",
                    "• Drag the crosshair on the brain — single or triplanar",
                    "• Read the network, Harvard-Oxford region and Brodmann area live",
                    "• Drag the divider to resize the subregion panel",
                ],
                "icon": "🧠"
            },
            {
                "title": "Step 4: Read the Multimodal Annotations",
                "description": "Understand the function, chemistry and genetics of a network",
                "details": [
                    "• Functional (Neurosynth): network-level meta-analytic cognitive terms",
                    "• Neurotransmitters (PET): network profiles and optional map/overlap profiles",
                    "• Transcriptomics (AHBA): receptor-gene expression with bidirectional mirroring by default",
                    "• Review nominal and BH-FDR flags separately; convergence is not a combined significance test",
                    "• If direct annotation fails, successful network-correspondence results are retained",
                ],
                "icon": "📊"
            },
            {
                "title": "Step 5: Interpret Inference and Direct Outputs",
                "description": "Distinguish overlap, spatial-null evidence, and profile-level diagnostics",
                "details": [
                    "• NCT p is the empirical spin-test proportion returned by CBIG; MBCT adds no +1",
                    "• 'Inference: available' means a numeric NCT p exists—not that the result is significant",
                    "• Unavailable inference is not imputed, and every network remains in the results table",
                    "• BH q is adjusted within the current run's stated target family; no broader grouped correction is applied",
                    "• Direct PET/AHBA p values are two-sided BrainSMASH surrogate p values with the +1 convention",
                    "• Occupied-unit counts quantify profile support; sparse-overlap warnings call for caution",
                    "• Agreement is direct-vs-network Pearson r; recovery requires nominal significance at both levels with the same sign",
                    "• First direct use may generate caches; later runs reuse exactly matching surrogates",
                ],
                "icon": "🔎"
            },
            {
                "title": "Step 6: Use the Brain Viewer",
                "description": "Visualize any map with full interactive controls",
                "details": [
                    "• Load an underlay and up to three overlays",
                    "• Switch Single / Triplanar / Glass Brain views",
                    "• Drag the crosshair (linked across planes) or type MNI to jump",
                    "• Adjust the threshold and minimum cluster size with sliders",
                    "• Open a true rotatable 3D surface in your browser",
                ],
                "icon": "🎯"
            },
            {
                "title": "Step 7: Work in the Utilities Toolbox",
                "description": "Prepare maps and run meta-analytic lookups",
                "details": [
                    "• Converter: resample a map to a standard MNI grid",
                    "• Threshold & Binarize; ROI Tool (build sphere/atlas + extract signal)",
                    "• Combine Maps: arithmetic or logical (conjunction/contrast)",
                    "• Term → Map and Coordinate → Terms (with MACM coactivation)",
                    "• Use 'Open in Viewer' to send any result to the Brain Viewer",
                ],
                "icon": "🔧"
            },
            {
                "title": "Step 8: Export & Save",
                "description": "Preserve results for reports, figures and later review",
                "details": [
                    "• Export correspondence and annotation tables as CSV with a JSON provenance sidecar",
                    "• Save figures as PNG / TIF / JPEG",
                    "• 'Sig. NIfTIs' saves significant-network masks when an atlas volume is resolved",
                    "• Direct results are written beside the input in '<input-name>_mbct_direct'",
                    "• 'Save Results' stores a full session you can reload later",
                ],
                "icon": "💾"
            },
        ]
        if 'core' == 'core':
            self.steps = [step for step in self.steps
                          if 'Use the Brain Viewer' not in step['title']
                          and 'Work in the Utilities Toolbox' not in step['title']]
        for index, step in enumerate(self.steps, 1):
            step['title'] = f"Step {index}:{step['title'].split(':', 1)[1]}"
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # Header
        header_layout = QHBoxLayout()
        self.title_label = QLabel()
        self.title_label.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        self.title_label.setStyleSheet("color: #38b6ff;")
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        
        # Step indicator
        self.step_indicator = QLabel()
        self.step_indicator.setFont(QFont("Segoe UI", 12))
        self.step_indicator.setStyleSheet("color: #a0b8d4;")
        header_layout.addWidget(self.step_indicator)
        layout.addLayout(header_layout)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setMaximum(len(self.steps) - 1)
        self.progress.setStyleSheet("""
            QProgressBar {
                background-color: #1a2a3a;
                border: 1px solid #2a3a5a;
                border-radius: 4px;
                height: 6px;
            }
            QProgressBar::chunk {
                background-color: #38b6ff;
            }
        """)
        layout.addWidget(self.progress)
        
        # Content area
        content_frame = QFrame()
        content_frame.setStyleSheet(
            "QFrame { background-color: #1a2a3a; border: 1px solid #2a3a5a; "
            "border-radius: 8px; padding: 30px; }"
        )
        content_layout = QVBoxLayout(content_frame)
        content_layout.setSpacing(15)
        
        # Icon and description
        desc_layout = QHBoxLayout()
        self.icon_label = QLabel()
        self.icon_label.setFont(QFont("Segoe UI", 48))
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setFixedSize(80, 80)
        desc_layout.addWidget(self.icon_label)
        
        self.description_label = QLabel()
        self.description_label.setFont(QFont("Segoe UI", 13))
        self.description_label.setStyleSheet("color: #dde6f0;")
        self.description_label.setWordWrap(True)
        desc_layout.addWidget(self.description_label)
        
        content_layout.addLayout(desc_layout)
        
        # Details list
        self.details_label = QLabel()
        self.details_label.setFont(QFont("Segoe UI", 11))
        self.details_label.setStyleSheet("color: #a0b8d4; line-height: 1.8;")
        self.details_label.setWordWrap(True)
        content_layout.addWidget(self.details_label)
        
        layout.addWidget(content_frame)
        
        # Navigation buttons
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(10)
        
        self.prev_btn = QPushButton("◀ Previous")
        self.prev_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a2a3a;
                color: #38b6ff;
                border: 1px solid #38b6ff;
                padding: 8px 20px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2a3a4a; }
            QPushButton:disabled {
                color: #5a6a7a;
                border-color: #2a3a5a;
            }
        """)
        self.prev_btn.clicked.connect(self.prev_step)
        nav_layout.addWidget(self.prev_btn)
        
        nav_layout.addStretch()
        
        self.next_btn = QPushButton("Next ▶")
        self.next_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a3a5a;
                color: #38b6ff;
                border: 1px solid #38b6ff;
                padding: 8px 20px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2a4a6a; }
        """)
        self.next_btn.clicked.connect(self.next_step)
        nav_layout.addWidget(self.next_btn)
        
        layout.addLayout(nav_layout)
        
        self.setLayout(layout)
        self.show_step(0)
    
    def show_step(self, index):
        """Display a specific step."""
        if 0 <= index < len(self.steps):
            self.current_step = index
            step = self.steps[index]
            
            self.title_label.setText(step["title"])
            self.icon_label.setText(step["icon"])
            self.description_label.setText(step["description"])
            self.details_label.setText("\n".join(step["details"]))
            self.step_indicator.setText(f"{index + 1} of {len(self.steps)}")
            self.progress.setValue(index)
            
            # Update button states
            self.prev_btn.setEnabled(index > 0)
            self.next_btn.setEnabled(index < len(self.steps) - 1)
    
    def next_step(self):
        """Go to next step."""
        if self.current_step < len(self.steps) - 1:
            self.show_step(self.current_step + 1)
    
    def prev_step(self):
        """Go to previous step."""
        if self.current_step > 0:
            self.show_step(self.current_step - 1)


class QuickStartTab(QWidget):
    """Quick start guide based on actual workflow."""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # Title
        title = QLabel("🚀 Get Started")
        title.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        title.setStyleSheet("color: #38b6ff;")
        layout.addWidget(title)
        
        # Scroll area
        scroll = QScrollArea()
        scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        scroll.setWidgetResizable(True)
        
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(15)
        
        steps = [
            ("1. Launch the App", [
                "✓ Windows: open MBCT from the Start menu (or desktop shortcut)",
                "✓ macOS: open MBCT from Applications (or Launchpad)",
                "✓ Linux: launch MBCT from your applications menu or the CLI",
                "✓ A splash screen appears, then the main window opens on Home",
            ]),
            ("2. Load a Map (Analysis Tab)", [
                "✓ Open the Analysis tab and click 'Browse…' to select a NIfTI",
                "✓ Confirm the detected space (FSLMNI2mm, fs_LR_32k, fsaverage6)",
                "✓ Choose the atlas via Space → Author → Atlas",
                "✓ Set Data Type (Metric / Hard / Soft) and threshold if needed",
            ]),
            ("3. Run the Analysis", [
                "✓ Set the nominal/FDR alpha; CBIG controls NCT rotations and returns the overlap metric",
                "✓ Optionally enable direct map-/overlap-level PET and AHBA annotation",
                "✓ Click 'Run Analysis' and monitor elapsed time and stage messages",
                "✓ Allow extra time for direct surrogates and first-use cache generation",
                "✓ Results open automatically when finished",
            ]),
            ("4. Explore Results", [
                "✓ Click a network in the table to select and highlight it",
                "✓ Drag the crosshair on the brain (single or triplanar)",
                "✓ Read the live region + Brodmann label under the crosshair",
                "✓ Review Functional / Neurotransmitter / Transcriptomic annotations",
                "✓ 'Inference: available' means a numeric NCT p value was returned; it does not mean significant",
                "✓ Inspect direct profiles, occupied units, sparse warnings, agreement, and recovery when enabled",
            ]),
            ("5. Interpret Statistics and Exports", [
                "✓ NCT p is returned by CBIG without a BrainSMASH-style +1; direct PET/AHBA p uses the two-sided +1 convention",
                "✓ BH q applies within the current run's stated target family, not a broader grouped correction",
                "✓ Occupied-unit counts and sparse warnings indicate the support available for direct profiles",
                "✓ Agreement is Pearson r; recovery counts nominally significant same-sign associations at both levels",
                "✓ Export CSV with JSON provenance, figures, significant-network NIfTIs when available, and sessions",
            ]),
            ("6. Visualize in the Brain Viewer", [
                "✓ Load an underlay and up to three overlays",
                "✓ Switch Single / Triplanar / Glass Brain; or open a 3D surface",
                "✓ Type MNI coordinates to jump the crosshair to a location",
                "✓ Use the threshold and cluster-size sliders to refine the map",
            ]),
            ("7. Use the Utilities Toolbox", [
                "✓ Convert a map to a standard MNI grid",
                "✓ Threshold/binarize, build ROIs, extract signal, combine maps",
                "✓ Generate a Neurosynth map from a term (Term → Map)",
                "✓ Decode a coordinate to terms, or build a coactivation (MACM) map",
                "✓ Click 'Open in Viewer' to inspect any result",
            ]),
            ("8. Export & Save", [
                "✓ Export CSV tables with a JSON provenance sidecar and figures as PNG/TIF/JPEG",
                "✓ 'Sig. NIfTIs' writes masks for significant networks when the atlas volume is resolved",
                "✓ Direct outputs are written beside the input in an '<input-name>_mbct_direct' folder",
                "✓ 'Save Results' stores a session you can reload later",
            ]),
        ]
        if 'core' == 'core':
            steps = [(step_title, items) for step_title, items in steps
                     if 'Visualize in the Brain Viewer' not in step_title
                     and 'Use the Utilities Toolbox' not in step_title]
        steps = [(f"{index}.{step_title.split('.', 1)[1]}", items)
                 for index, (step_title, items) in enumerate(steps, 1)]
        
        for step_title, step_items in steps:
            card = self._create_step_card(step_title, step_items)
            scroll_layout.addWidget(card)
        
        # Tips section
        tips_card = self._create_tips_card()
        scroll_layout.addWidget(tips_card)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        self.setLayout(layout)
    
    def _create_step_card(self, title, items):
        """Create a step card."""
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #1a2a3a; border: 1px solid #2a3a5a; "
            "border-radius: 6px; padding: 15px; }"
        )
        
        layout = QVBoxLayout(card)
        layout.setSpacing(10)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #38b6ff;")
        layout.addWidget(title_label)
        
        for item in items:
            item_label = QLabel(item)
            item_label.setFont(QFont("Segoe UI", 10))
            item_label.setStyleSheet("color: #a0b8d4;")
            item_label.setWordWrap(True)
            layout.addWidget(item_label)
        
        return card
    
    def _create_tips_card(self):
        """Create tips card."""
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #1a3a2a; border: 1px solid #2a5a4a; "
            "border-left: 4px solid #34d399; border-radius: 6px; padding: 15px; }"
        )
        
        layout = QVBoxLayout(card)
        layout.setSpacing(10)
        
        title = QLabel("💡 Pro Tips")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #34d399;")
        layout.addWidget(title)
        
        tips = [
            "• Use the Walkthrough for guided, step-by-step instructions",
            "• Crosshairs are draggable in Results; triplanar planes stay linked",
            "• Click any location to read its Harvard-Oxford region and Brodmann area",
            "• Treat PET/AHBA agreement as convergent spatial evidence, not causal proof",
            "• A stationary progress bar during direct annotation does not necessarily mean the run has stopped",
            "• On Windows, reusable caches are stored under %APPDATA%\\MBCT in direct_cache, neuromaps_cache, and ahba_cache",
            "• Switch light/dark themes anytime from the top-right toggle",
            "• Save a session ('Save Results') to reload your analysis later without recomputing",
        ]
        if 'core' != 'core':
            tips.insert(5, "• Meta-analysis tools read a local Neurosynth corpus once the resource is installed")
        
        for tip in tips:
            tip_label = QLabel(tip)
            tip_label.setFont(QFont("Segoe UI", 10))
            tip_label.setStyleSheet("color: #a0b8d4;")
            tip_label.setWordWrap(True)
            layout.addWidget(tip_label)
        
        return card


class HomeTab(QWidget):
    """Home tab — now just the redesigned Welcome screen.
    (Features, Walkthrough and Quick Start moved to the Help → Manual tab.)"""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(WelcomeTab())
        self.setLayout(layout)
