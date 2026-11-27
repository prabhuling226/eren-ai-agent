from PyQt5.QtWidgets import QApplication, QLabel, QWidget, QVBoxLayout
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap, QPainter
import os


class MikasaPet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        # --- Mikasa image ---
        self.label = QLabel(self)
        img_path = os.path.join(os.path.dirname(__file__), "mikasa.png")
        pix = QPixmap(img_path)
        if not pix.isNull():
            self.label.setPixmap(pix.scaled(200, 320, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.label.setText("Mikasa")
            self.label.setStyleSheet(
                "color: white; font-size: 24px; font-weight: bold; "
                "background: rgba(0,0,0,150); border-radius: 10px; padding: 8px;"
            )
        self.label.adjustSize()

        # --- Speech bubble ---
        self.bubble = QLabel(self)
        self.bubble.setWordWrap(True)
        self.bubble.setStyleSheet(
            "background: rgba(255,255,255,230); color: #111; "
            "border: 2px solid #333; border-radius: 12px; "
            "padding: 8px; font-size: 13px;"
        )
        self.bubble.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.bubble.setFixedWidth(240)
        self.bubble.hide()

        # --- Layout ---
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.bubble, alignment=Qt.AlignHCenter)
        layout.addWidget(self.label, alignment=Qt.AlignHCenter)
        self.setLayout(layout)

        # --- Initial position (bottom-right) ---
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 280, screen.height() - 450)

        self._drag_pos = None
        self._bubble_timer = None

    # ---------- Drag ----------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    # ---------- Speech bubble ----------
    def say(self, text: str, duration_ms: int = 5000):
        if not text:
            return
        self.bubble.setText(text)
        self.bubble.adjustSize()
        self.bubble.show()
        self.adjustSize()

        if self._bubble_timer:
            self._bubble_timer.stop()
        self._bubble_timer = QTimer(self)
        self._bubble_timer.setSingleShot(True)
        self._bubble_timer.timeout.connect(self.bubble.hide)
        self._bubble_timer.start(duration_ms)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if self.label.pixmap() and not self.label.pixmap().isNull():
            painter.drawPixmap(self.label.x(), self.label.y(), self.label.pixmap())