from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextCursor, QTextCharFormat, QColor


class CodeViewerDialog(QDialog):
    def __init__(self, file_path: str, line_no: int, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Kod Görüntüleyici")
        self.resize(900, 600)

        layout = QVBoxLayout(self)

        info = QLabel(f"Dosya: {file_path} | Satır: {line_no}")
        layout.addWidget(info)

        self.code_text = QTextEdit()
        self.code_text.setReadOnly(True)
        font = QFont("Monospace")
        font.setPointSize(9)
        self.code_text.setFont(font)
        layout.addWidget(self.code_text)

        close_btn = QPushButton("Kapat")
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)

        self._load_code(file_path, line_no)

    def _load_code(self, file_path: str, line_no: int) -> None:
        try:
            path = Path(file_path)
            if not path.exists():
                self.code_text.setPlainText(f"Dosya bulunamadi: {file_path}")
                return

            source = path.read_text(encoding="utf-8", errors="ignore")
            lines = source.splitlines()

            numbered_lines: list[str] = []
            for idx, line_content in enumerate(lines, start=1):
                numbered_lines.append(f"{idx:5d}: {line_content}")

            self.code_text.setPlainText("\n".join(numbered_lines))

            cursor = self.code_text.textCursor()
            
            target_line = line_no
            if 0 < target_line <= len(numbered_lines):
                block = self.code_text.document().findBlockByLineNumber(target_line - 1)
                if block.isValid():
                    cursor.setPosition(block.position())
                    
                    char_fmt = QTextCharFormat()
                    char_fmt.setBackground(QColor(255, 255, 0, 100))
                    char_fmt.setForeground(QColor(0, 0, 0))
                    
                    cursor.select(QTextCursor.LineUnderCursor)
                    cursor.mergeCharFormat(char_fmt)

            cursor.setPosition(self.code_text.document().findBlockByLineNumber(max(0, target_line - 1)).position())
            self.code_text.setTextCursor(cursor)
            self.code_text.ensureCursorVisible()

        except Exception as exc:
            self.code_text.setPlainText(f"Hata: {exc}")
