from __future__ import annotations

from pathlib import Path


def discover_java_files(project_root: Path) -> list[Path]:
    return sorted(path for path in project_root.rglob("*.java") if path.is_file())


def detect_entry_points(java_files: list[Path]) -> list[Path]:
    entry_points: list[Path] = []
    marker = "public static void main("

    for java_file in java_files:
        try:
            source = java_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if marker in source:
            entry_points.append(java_file)

    return entry_points


def select_analysis_scope(project_root: Path) -> tuple[list[Path], list[Path], bool]:
    java_files = discover_java_files(project_root)
    entry_points = detect_entry_points(java_files)

    if entry_points:
        return entry_points, java_files, False
    return java_files, java_files, True
