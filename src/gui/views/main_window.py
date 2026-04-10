from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread
from PySide6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QSplitter,
    QTableView,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from gui.models.findings_table_model import FindingsTableModel
from gui.views.code_viewer_dialog import CodeViewerDialog
from gui.workers.analysis_worker import AnalysisWorker
from reporting.output import write_reports


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Java Guvenlik Analiz")
        self.resize(1200, 760)

        self._thread: QThread | None = None
        self._worker: AnalysisWorker | None = None
        self._last_result: dict | None = None

        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Java proje klasoru secin")

        self.browse_button = QPushButton("Klasor Sec")
        self.analyze_button = QPushButton("Analizi Baslat")
        self.export_button = QPushButton("Raporu Disa Aktar")
        self.export_button.setEnabled(False)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        self.status_label = QLabel("Hazir")
        self.summary_label = QLabel("Bulgu: 0 | Parse hata: 0 | Gate: -")

        self.table_model = FindingsTableModel([])
        self.table = QTableView()
        self.table.setModel(self.table_model)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setSelectionMode(QTableView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)

        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setPlaceholderText("Tablodan bir bulgu secerek detaylari gorun")

        self._build_layout()
        self._wire_events()
        self._apply_style()

    def _build_layout(self) -> None:
        root = QWidget(self)
        layout = QVBoxLayout(root)

        top = QGridLayout()
        top.addWidget(QLabel("Proje"), 0, 0)
        top.addWidget(self.path_input, 0, 1)
        top.addWidget(self.browse_button, 0, 2)
        top.addWidget(self.analyze_button, 0, 3)
        top.addWidget(self.export_button, 0, 4)
        layout.addLayout(top)

        progress_row = QHBoxLayout()
        progress_row.addWidget(self.progress_bar, 1)
        progress_row.addWidget(self.status_label)
        layout.addLayout(progress_row)
        layout.addWidget(self.summary_label)

        splitter = QSplitter()
        splitter.addWidget(self.table)
        splitter.addWidget(self.detail_text)
        splitter.setSizes([780, 420])
        layout.addWidget(splitter, 1)

        self.setCentralWidget(root)

    def _wire_events(self) -> None:
        self.browse_button.clicked.connect(self._select_project_dir)
        self.analyze_button.clicked.connect(self._start_analysis)
        self.export_button.clicked.connect(self._export_report)
        self.table.selectionModel().selectionChanged.connect(self._show_selected_detail)
        self.table.doubleClicked.connect(self._show_code_viewer)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow { background: #f6f7fb; }
            QLabel { color: #24324a; font-size: 13px; }
            QLineEdit { background: white; border: 1px solid #cfd6e6; border-radius: 6px; padding: 6px; }
            QPushButton {
                background: #1455d9;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 7px 12px;
                font-weight: 600;
            }
            QPushButton:disabled { background: #9fb3df; color: #f3f6ff; }
            QTableView { background: white; border: 1px solid #d6deef; }
            QTextEdit { background: white; border: 1px solid #d6deef; }
            """
        )

    def _select_project_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Java proje klasoru sec")
        if folder:
            self.path_input.setText(folder)

    def _start_analysis(self) -> None:
        project_path = self.path_input.text().strip()
        if not project_path:
            QMessageBox.warning(self, "Eksik bilgi", "Lutfen once bir proje klasoru secin")
            return

        self.analyze_button.setEnabled(False)
        self.export_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("Analiz baslatildi")
        self.summary_label.setText("Analiz calisiyor...")
        self.detail_text.clear()
        self.table_model.set_findings([])

        self._thread = QThread(self)
        self._worker = AnalysisWorker(Path(project_path))
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)

        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)

        self._thread.start()

    def _on_progress(self, percent: int, message: str) -> None:
        self.progress_bar.setValue(percent)
        self.status_label.setText(message)

    def _on_finished(self, result: dict) -> None:
        self._last_result = result
        findings = result.get("findings", [])
        parse_errors = result.get("parse_errors", [])
        gate = result.get("quality_gate", {"status": "-"})

        self.table_model.set_findings(findings)
        self.summary_label.setText(
            f"Bulgu: {len(findings)} | Parse hata: {len(parse_errors)} | Gate: {gate.get('status', '-')}"
        )
        self.status_label.setText("Hazir")
        self.progress_bar.setValue(100)
        self.analyze_button.setEnabled(True)
        self.export_button.setEnabled(True)

        if parse_errors:
            first = parse_errors[0]
            self.detail_text.setPlainText(
                "Parse hatasi olan dosyalar var.\n\n"
                f"Ilk hata dosyasi: {first.get('file', '')}\n"
                f"Hata: {first.get('error', '')}"
            )

    def _on_failed(self, error_message: str) -> None:
        self.status_label.setText("Hata")
        self.progress_bar.setValue(0)
        self.summary_label.setText("Analiz basarisiz")
        self.analyze_button.setEnabled(True)
        QMessageBox.critical(self, "Analiz hatasi", error_message)

    def _show_selected_detail(self) -> None:
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            return

        row = selected[0].row()
        finding = self.table_model.get_finding(row)
        if not finding:
            return

        detail = (
            f"Dosya: {finding.get('file', '')}\n"
            f"Satir: {finding.get('line', '')}\n"
            f"Kural: {finding.get('rule_id', '')}\n"
            f"CWE: {finding.get('cwe_id', '')}\n"
            f"Siddet: {finding.get('severity', '')}\n"
            f"Baslik: {finding.get('title', '')}\n\n"
            f"Aciklama:\n{finding.get('description', '')}\n\n"
            f"Kanit:\n{finding.get('evidence', '')}"
        )
        self.detail_text.setPlainText(detail)

    def _export_report(self) -> None:
        if not self._last_result:
            QMessageBox.information(self, "Bilgi", "Once bir analiz calistirin")
            return

        output_dir = QFileDialog.getExistingDirectory(self, "Rapor klasoru sec")
        if not output_dir:
            return

        report_paths = write_reports(
            findings=self._last_result.get("findings", []),
            parse_errors=self._last_result.get("parse_errors", []),
            output_dir=Path(output_dir),
            report_format="all",
            scanned_files=self._last_result.get("scanned_files", []),
        )

        QMessageBox.information(
            self,
            "Rapor olustu",
            "\n".join(str(path) for path in report_paths),
        )

    def _show_code_viewer(self) -> None:
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            return

        row = selected[0].row()
        finding = self.table_model.get_finding(row)
        if not finding:
            return

        file_path = str(finding.get("file", ""))
        line_no = int(finding.get("line", 0))

        if file_path and line_no > 0:
            dialog = CodeViewerDialog(file_path, line_no, self)
            dialog.exec()
