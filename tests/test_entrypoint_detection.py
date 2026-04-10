from __future__ import annotations

from pathlib import Path

from scanner.discovery import select_analysis_scope


def test_with_main_uses_entrypoint_scope() -> None:
    project = Path(__file__).parent / "fixtures" / "with_main"
    scope, all_files, fallback = select_analysis_scope(project)

    assert fallback is False
    assert len(all_files) >= 1
    assert len(scope) == 1


def test_without_main_falls_back_to_all_files() -> None:
    project = Path(__file__).parent / "fixtures" / "without_main"
    scope, all_files, fallback = select_analysis_scope(project)

    assert fallback is True
    assert len(all_files) == len(scope)
