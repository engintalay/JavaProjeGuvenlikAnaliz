from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from parser.ts_java import parse_many
from reporting.output import evaluate_quality_gate
from rules.reliability import analyze_reliability
from rules.security import analyze_security
from rules.smells import analyze_smells
from scanner.discovery import discover_java_files


class AnalysisWorker(QObject):
    progress = Signal(int, str)
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, project_path: Path) -> None:
        super().__init__()
        self.project_path = project_path

    def run(self) -> None:
        try:
            self.progress.emit(5, "Proje dogrulaniyor")
            if not self.project_path.exists() or not self.project_path.is_dir():
                raise ValueError(f"Gecersiz proje klasoru: {self.project_path}")

            self.progress.emit(20, "Java dosyalari kesfediliyor")
            java_files = discover_java_files(self.project_path)
            if not java_files:
                raise ValueError("Secilen klasorde Java dosyasi bulunamadi")

            self.progress.emit(45, "Dosyalar parse ediliyor")
            parsed_files = parse_many(java_files)

            findings: list[dict[str, str | int]] = []
            parse_errors: list[dict[str, str]] = []

            self.progress.emit(70, "Kurallar calistiriliyor")
            for parsed in parsed_files:
                if parsed.error:
                    parse_errors.append({"file": str(parsed.path), "error": parsed.error})
                for finding in analyze_security(parsed.path, parsed.source):
                    findings.append(finding.to_dict())
                for finding in analyze_reliability(parsed.path, parsed.source):
                    findings.append(finding.to_dict())
                for finding in analyze_smells(parsed.path, parsed.source):
                    findings.append(finding.to_dict())

            gate = evaluate_quality_gate(findings, parse_errors)
            self.progress.emit(100, "Analiz tamamlandi")
            self.finished.emit(
                {
                    "project_path": str(self.project_path),
                    "scanned_files": [str(path) for path in java_files],
                    "findings": findings,
                    "parse_errors": parse_errors,
                    "quality_gate": gate,
                }
            )
        except Exception as exc:
            self.failed.emit(str(exc))
