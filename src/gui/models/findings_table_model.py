from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt


class FindingsTableModel(QAbstractTableModel):
    HEADERS = ["File", "Line", "Severity", "Rule", "CWE", "Title"]

    def __init__(self, findings: list[dict[str, str | int]] | None = None) -> None:
        super().__init__()
        self.findings: list[dict[str, str | int]] = findings or []

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self.findings)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> str | int | None:
        if not index.isValid() or role != Qt.DisplayRole:
            return None

        finding = self.findings[index.row()]
        column = index.column()

        if column == 0:
            return str(finding.get("file", ""))
        if column == 1:
            return int(finding.get("line", 0))
        if column == 2:
            return str(finding.get("severity", ""))
        if column == 3:
            return str(finding.get("rule_id", ""))
        if column == 4:
            return str(finding.get("cwe_id", ""))
        if column == 5:
            return str(finding.get("title", ""))
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> str | None:
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal and 0 <= section < len(self.HEADERS):
            return self.HEADERS[section]
        return None

    def set_findings(self, findings: list[dict[str, str | int]]) -> None:
        self.beginResetModel()
        self.findings = findings
        self.endResetModel()

    def get_finding(self, row: int) -> dict[str, str | int] | None:
        if row < 0 or row >= len(self.findings):
            return None
        return self.findings[row]
