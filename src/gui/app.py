from __future__ import annotations


def run_gui() -> int:
    try:
        from PySide6.QtWidgets import QApplication
    except Exception:
        return 1

    from gui.views.main_window import MainWindow

    app = QApplication([])
    window = MainWindow()
    window.show()
    return app.exec()
