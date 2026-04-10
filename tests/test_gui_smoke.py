from __future__ import annotations

from gui.models.findings_table_model import FindingsTableModel


def test_model_smoke() -> None:
    model = FindingsTableModel([])
    assert model.findings == []
