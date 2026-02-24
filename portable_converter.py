import sys
import os
import subprocess
import json
import time
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QPushButton, 
                             QFileDialog, QListWidget, QComboBox, QLabel, 
                             QLineEdit, QHBoxLayout, QProgressBar, QGroupBox, 
                             QFrame, QSplitter, QMessageBox, QColorDialog, QMenu, QAbstractItemView)
from PyQt6.QtGui import QPixmap, QColor, QAction
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QEvent, QTimer

# --- Worker Thread ---
class ConverterThread(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    finished_all = pyqtSignal()

    def __init__(self, files, output_format, speed, output_folder, ffmpeg_path, prefix, suffix):
        super().__init__()
        self.files = files
        self.output_format = output_format
        self.speed = speed
        self.output_folder = output_folder
        self.ffmpeg_path = ffmpeg_path
        self.prefix = prefix
        self.suffix = suffix
        self._is_running = True

    def run(self):
        total = len(self.files)
        for i, file_path in enumerate(self.files):
            if not self._is_running: break
            
            input_path = Path(file_path)
            new_name = f"{self.prefix}{input_path.stem}{self.suffix}.{self.output_format}"
            output_file = Path(self.output_folder) / new_name
            cmd = [self.ffmpeg_path, '-y', '-i', str(input_path)]
            if self.output_format in ['mp4', 'mkv', 'mov', 'webp', 'gif']:
                cmd.extend(['-preset', self.speed])
            cmd.append(str(output_file))
            
            try:
                creation_flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                subprocess.run(cmd, check=True, creationflags=creation_flags)
                self.status.emit(f"Completed: {new_name}")
            except Exception as e:
                self.status.emit(f"Error: {str(e)}")
            
            self.progress.emit(int(((i + 1) / total) * 100))
        self.finished_all.emit()

    def stop(self):
        self._is_running = False

# --- Main Application Window ---
class MediaStudio(QWidget):
    def __init__(self):
        super().__init__()
        
        # Path Logic
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            
        self.ffmpeg_exe = os.path.join(base_dir, "ffmpeg.exe")
        self.ffprobe_exe = os.path.join(base_dir, "ffprobe.exe")
        self.cache_dir = os.path.join(base_dir, "cache")
        if not os.path.exists(self.cache_dir): os.makedirs(self.cache_dir)

        # Theme Palette
        self.theme = {
            "bg": "#181b2c",          
            "panel": "#23273a",       
            "fg": "#ffffff",          
            "sub_text": "#a0aec0",    
            "accent": "#ff4b6e",      
            "accent_grad": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff7eb3, stop:1 #ff758c)", 
            "input_bg": "#151925",    
            "border": "#2d3246"       
        }

        self.format_map = {
            "video": ["mp4", "mkv", "mov", "avi", "webm", "gif"],
            "audio": ["mp3", "wav", "flac", "ogg", "m4a", "aac"],
            "image": ["jpg", "png", "webp", "bmp", "tiff"],
            "document": ["pdf", "txt"]
        }
        
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        self.setWindowTitle("Media Studio Pro")
        self.resize(1180, 700)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # --- LEFT PANEL ---
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(15)

        # Header
        header_row = QHBoxLayout()
        title_label = QLabel("Media Queue")
        title_label.setObjectName("header")
        header_row.addWidget(title_label)
        
        self.btn_theme = QPushButton("🎨 Theme")
        self.btn_theme.setFixedSize(80, 30)
        self.btn_theme.clicked.connect(self.open_theme_menu)
        header_row.addWidget(self.btn_theme)
        left_layout.addLayout(header_row)

        # File List
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.file_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.file_list.itemClicked.connect(self.handle_selection)
        self.file_list.itemDoubleClicked.connect(self.preview_file)
        self.file_list.viewport().installEventFilter(self) 
        left_layout.addWidget(self.file_list)

        # Action Buttons
        btn_row = QHBoxLayout()
        self.btn_add = QPushButton("+ Add Files")
        self.btn_add.setObjectName("action_btn")
        self.btn_add.clicked.connect(self.add_files)
        self.btn_clear = QPushButton("Clear")
        self.btn_clear.clicked.connect(self.clear_all)
        btn_row.addWidget(self.btn_add)
        btn_row.addWidget(self.btn_clear)
        left_layout.addLayout(btn_row)

        # Settings Group
        self.settings_group = QGroupBox("Configuration")
        s_layout = QVBoxLayout()
        s_layout.setSpacing(15)
        
        row1 = QHBoxLayout()
        self.format_combo = QComboBox()
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["ultrafast", "medium", "slow"])
        row1.addWidget(QLabel("Format:"))
        row1.addWidget(self.format_combo)
        row1.addWidget(QLabel("Speed:"))
        row1.addWidget(self.speed_combo)
        s_layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.prefix_in = QLineEdit(); self.prefix_in.setPlaceholderText("Prefix")
        self.suffix_in = QLineEdit(); self.suffix_in.setPlaceholderText("Suffix")
        row2.addWidget(QLabel("Rename:"))
        row2.addWidget(self.prefix_in)
        row2.addWidget(self.suffix_in)
        s_layout.addLayout(row2)
        
        self.settings_group.setLayout(s_layout)
        left_layout.addWidget(self.settings_group)

        # Output
        dest_layout = QHBoxLayout()
        self.dest_path = QLineEdit()
        self.dest_path.setPlaceholderText("Select output folder...")
        self.btn_browse = QPushButton("📂")
        self.btn_browse.setFixedSize(40, 35)
        self.btn_browse.clicked.connect(self.browse_output)
        dest_layout.addWidget(self.dest_path)
        dest_layout.addWidget(self.btn_browse)
        left_layout.addLayout(dest_layout)

        # Progress
        self.pbar = QProgressBar()
        self.pbar.setTextVisible(False)
        self.pbar.setFixedHeight(6)
        left_layout.addWidget(self.pbar)
        
        self.status_label = QLabel("Ready")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.addWidget(self.status_label)
        
        self.btn_start = QPushButton("Start Conversion")
        self.btn_start.setObjectName("primary_btn")
        self.btn_start.setFixedHeight(50)
        self.btn_start.clicked.connect(self.start_conversion)
        left_layout.addWidget(self.btn_start)

        # --- RIGHT PANEL ---
        self.detail_panel = QFrame()
        self.detail_panel.setFixedWidth(340)
        self.detail_panel.setObjectName("detail_panel")
        
        d_layout = QVBoxLayout(self.detail_panel)
        d_layout.setContentsMargins(20, 20, 20, 20)

        self.thumb_label = QLabel("No Selection")
        self.thumb_label.setFixedSize(300, 200)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setObjectName("thumbnail")
        
        self.info_label = QLabel("Select a file to view details.")
        self.info_label.setWordWrap(True)
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.info_label.setObjectName("info_text")

        d_layout.addWidget(self.thumb_label)
        d_layout.addWidget(self.info_label)
        d_layout.addStretch()

        main_layout.addWidget(left_widget, 1)
        main_layout.addWidget(self.detail_panel, 0)

    def apply_styles(self):
        css = f"""
            QWidget {{
                background-color: {self.theme['bg']};
                color: {self.theme['fg']};
                font-family: 'Segoe UI', sans-serif;
                font-size: 14px;
            }}
            QLabel#header {{
                font-size: 20px;
                font-weight: bold;
                color: {self.theme['fg']};
                padding-bottom: 5px;
            }}
            QListWidget {{
                background-color: transparent;
                border: none;
                outline: 0;
            }}
            QListWidget::item {{
                background-color: {self.theme['panel']};
                border-radius: 12px;
                margin-bottom: 8px;
                padding: 12px;
                border: 1px solid transparent;
            }}
            QListWidget::item:selected {{
                border: 1px solid {self.theme['accent']};
                background-color: {self.theme['panel']};
            }}
            QListWidget::item:hover {{
                background-color: #2a2e42;
            }}
            QLineEdit, QComboBox {{
                background-color: {self.theme['input_bg']};
                border: 1px solid {self.theme['border']};
                border-radius: 8px;
                padding: 8px;
                color: #e2e8f0;
                selection-background-color: {self.theme['accent']};
            }}
            QComboBox::drop-down {{ border: none; }}
            QPushButton {{
                background-color: {self.theme['panel']};
                border: 1px solid {self.theme['border']};
                border-radius: 10px;
                padding: 8px 15px;
                color: {self.theme['fg']};
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: #2d3246;
            }}
            QPushButton#primary_btn, QPushButton#action_btn {{
                background-color: {self.theme['accent_grad']};
                border: none;
                color: white;
            }}
            QPushButton#primary_btn:hover, QPushButton#action_btn:hover {{
                background-color: {self.theme['accent']};
            }}
            QGroupBox {{
                border: 1px solid {self.theme['border']};
                border-radius: 12px;
                margin-top: 22px;
                background-color: {self.theme['panel']};
                font-weight: bold;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
                left: 10px;
                color: {self.theme['accent']};
            }}
            QFrame#detail_panel {{
                background-color: {self.theme['panel']};
                border-radius: 20px;
            }}
            QLabel#thumbnail {{
                background-color: {self.theme['input_bg']};
                border-radius: 12px;
                border: 1px solid {self.theme['border']};
            }}
            QLabel#info_text {{
                color: {self.theme['sub_text']};
                margin-top: 15px;
                font-size: 13px;
                line-height: 140%;
            }}
            QProgressBar {{
                background-color: {self.theme['input_bg']};
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background-color: {self.theme['accent']};
                border-radius: 3px;
            }}
        """
        self.setStyleSheet(css)

    def open_theme_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(f"QMenu {{ background: {self.theme['panel']}; color: white; border: 1px solid {self.theme['border']}; }} QMenu::item:selected {{ background: {self.theme['accent']}; }}")
        actions = [("Change Accent", 'accent')]
        for name, key in actions:
            action = QAction(name, self)
            action.triggered.connect(lambda checked, k=key: self.pick_color(k))
            menu.addAction(action)
        menu.exec(self.btn_theme.mapToGlobal(self.btn_theme.rect().bottomLeft()))

    def pick_color(self, key):
        current = QColor(self.theme[key])
        color = QColorDialog.getColor(current, self, "Select Color")
        if color.isValid():
            self.theme[key] = color.name()
            if key == 'accent':
                self.theme['accent_grad'] = color.name()
            self.apply_styles()

    def eventFilter(self, source, event):
        if (event.type() == QEvent.Type.MouseButtonDblClick and 
            source is self.file_list.viewport()):
            item = self.file_list.itemAt(event.pos())
            if not item:
                self.flash_border()
                QTimer.singleShot(150, self.add_files)
                return True
        return super().eventFilter(source, event)

    def flash_border(self):
        self.file_list.setStyleSheet(f"""
            QListWidget {{ background: transparent; border: 2px solid {self.theme['accent']}; border-radius: 12px; }}
            QListWidget::item {{ background-color: {self.theme['panel']}; border-radius: 12px; margin-bottom: 8px; padding: 12px; }}
        """)
        QTimer.singleShot(300, self.apply_styles)

    def add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Select Media Files")
        if files:
            self.file_list.addItems(files)
            self.file_list.setCurrentRow(self.file_list.count() - 1)

    def clear_all(self):
        self.file_list.clear()
        self.info_label.setText("Queue Cleared.")
        self.thumb_label.clear()
        self.thumb_label.setText("No Selection")

    def preview_file(self, item):
        try: os.startfile(item.text())
        except: pass

    def handle_selection(self, item):
        path = item.text()
        if not os.path.exists(path): return

        ext = Path(path).suffix.lower()
        m_type = "unknown"
        if ext in ['.pdf', '.txt', '.doc']: m_type = "document"
        elif ext in ['.jpg', '.png', '.bmp', '.webp']: m_type = "image"
        
        # --- IMPROVED PROBE LOGIC ---
        if m_type == "unknown" and os.path.exists(self.ffprobe_exe):
            try:
                cmd = [self.ffprobe_exe, "-v", "error", "-show_entries", "stream=codec_type,codec_name,disposition", "-of", "json", path]
                res = subprocess.run(cmd, capture_output=True, text=True, creationflags=0x08000000)
                data = json.loads(res.stdout)
                streams = data.get('streams', [])
                
                has_audio = False
                has_real_video = False

                for s in streams:
                    if s['codec_type'] == 'audio':
                        has_audio = True
                    elif s['codec_type'] == 'video':
                        # Check if it's album art (attached_pic) OR if it is MJPEG/PNG inside an audio container
                        disposition = s.get('disposition', {})
                        codec = s.get('codec_name', '').lower()
                        
                        is_art = disposition.get('attached_pic') == 1 or codec in ['mjpeg', 'png', 'jpg']
                        
                        if not is_art:
                            has_real_video = True

                if has_real_video:
                    m_type = "video"
                elif has_audio:
                    m_type = "audio"
                else:
                    m_type = "video" # Default fallback
            except: 
                m_type = "video"

        self.format_combo.clear()
        if m_type in self.format_map:
            self.format_combo.addItems(self.format_map[m_type])
            self.format_combo.setEnabled(True)
        else:
            self.format_combo.addItem("Copy Source")
            self.format_combo.setEnabled(False)

        size_mb = round(os.path.getsize(path) / (1024 * 1024), 2)
        self.info_label.setText(f"<h3 style='color:white; margin:0;'>{Path(path).name}</h3><br><span style='color:{self.theme['accent']}'>{m_type.upper()}</span> | {size_mb} MB")
        self.generate_thumbnail(path, m_type)

    def generate_thumbnail(self, path, m_type):
        thumb_path = os.path.join(self.cache_dir, "preview.jpg")
        self.thumb_label.setText("Loading...")
        cmd = []
        
        # --- THUMBNAIL LOGIC ---
        if m_type == "video":
            cmd = [self.ffmpeg_exe, "-y", "-i", path, "-ss", "00:00:03", "-vframes", "1", thumb_path]
        elif m_type == "image":
            cmd = [self.ffmpeg_exe, "-y", "-i", path, "-vf", "scale=300:-1", thumb_path]
        elif m_type == "audio":
            # UPDATED: Specifically try to extract embedded art using map
            cmd = [self.ffmpeg_exe, "-y", "-i", path, "-map", "0:v", "-c", "copy", "-vframes", "1", thumb_path]
            
        if cmd and os.path.exists(self.ffmpeg_exe):
            subprocess.run(cmd, capture_output=True, creationflags=0x08000000)
            if os.path.exists(thumb_path) and os.path.getsize(thumb_path) > 0:
                self.thumb_label.setPixmap(QPixmap(thumb_path).scaled(290, 200, Qt.AspectRatioMode.KeepAspectRatio))
                self.thumb_label.setText("")
            else:
                self.thumb_label.setText(f"No Artwork")
        else:
            self.thumb_label.setText(f"{m_type.upper()}")

    def browse_output(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder: self.dest_path.setText(folder)

    def start_conversion(self):
        files = [self.file_list.item(i).text() for i in range(self.file_list.count())]
        if not files or not self.dest_path.text(): 
            QMessageBox.warning(self, "Missing Info", "Please add files and select an output folder.")
            return

        self.btn_start.setEnabled(False)
        self.pbar.setValue(0)
        self.status_label.setText("Processing...")
        
        self.worker = ConverterThread(
            files, self.format_combo.currentText(), self.speed_combo.currentText(),
            self.dest_path.text(), self.ffmpeg_exe, self.prefix_in.text(), self.suffix_in.text()
        )
        self.worker.progress.connect(self.pbar.setValue)
        self.worker.status.connect(self.status_label.setText)
        self.worker.finished_all.connect(lambda: [self.btn_start.setEnabled(True), QMessageBox.information(self, "Done", "Batch Complete!")])
        self.worker.start()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MediaStudio()
    window.show()
    sys.exit(app.exec())