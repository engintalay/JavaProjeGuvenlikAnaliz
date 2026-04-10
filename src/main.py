from __future__ import annotations

import argparse
from pathlib import Path

from parser.ts_java import parse_many
from reporting.output import evaluate_quality_gate, print_terminal_summary, write_reports
from rules.reliability import analyze_reliability
from rules.security import analyze_security
from rules.smells import analyze_smells
from scanner.discovery import discover_java_files, select_analysis_scope

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Java guvenlik analiz araci")
    parser.add_argument("project_path", type=Path, help="Analiz edilecek Java proje klasoru")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"), help="Rapor cikti klasoru")
    parser.add_argument("--format", choices=["json", "txt", "md", "all"], default="all")
    parser.add_argument("--severity", choices=["low", "medium", "high", "critical"], default=None)
    parser.add_argument(
        "--fail-on-quality-gate",
        action="store_true",
        help="Quality gate FAIL durumunda cikis kodunu 2 yap",
    )
    parser.add_argument(
        "--entrypoint-only",
        action="store_true",
        help="Sadece giris noktasi dosyalarini tara (varsayilan: tum Java dosyalari)",
    )
    return parser.parse_args()


def _validate_project(path: Path) -> None:
    if not path.exists():
        raise SystemExit(f"Proje klasoru bulunamadi: {path}")
    if not path.is_dir():
        raise SystemExit(f"Girilen yol klasor degil: {path}")
    java_files = discover_java_files(path)
    if not java_files:
        raise SystemExit(f"Klasorde Java dosyasi bulunamadi: {path}")


def _apply_severity_filter(findings: list[dict[str, str | int]], min_severity: str | None) -> list[dict[str, str | int]]:
    if not min_severity:
        return findings
    threshold = SEVERITY_ORDER[min_severity]
    return [
        finding
        for finding in findings
        if SEVERITY_ORDER.get(str(finding.get("severity", "low")), 1) >= threshold
    ]


def main() -> int:
    args = _parse_args()
    _validate_project(args.project_path)

    scope_files, all_java_files, used_fallback = select_analysis_scope(args.project_path)
    if not args.entrypoint_only:
        scope_files = all_java_files
        used_fallback = False
    parsed_files = parse_many(scope_files)

    findings: list[dict[str, str | int]] = []
    parse_errors: list[dict[str, str]] = []

    for parsed in parsed_files:
        if parsed.error:
            parse_errors.append({"file": str(parsed.path), "error": parsed.error})
        for finding in analyze_security(parsed.path, parsed.source):
            findings.append(finding.to_dict())
        for finding in analyze_reliability(parsed.path, parsed.source):
            findings.append(finding.to_dict())
        for finding in analyze_smells(parsed.path, parsed.source):
            findings.append(finding.to_dict())

    findings = _apply_severity_filter(findings, args.severity)
    report_paths = write_reports(
        findings,
        parse_errors,
        args.output_dir,
        args.format,
        scanned_files=[str(path) for path in scope_files],
    )
    quality_gate = evaluate_quality_gate(findings, parse_errors)

    print_terminal_summary(findings, parse_errors)
    print(f"Total Java files discovered: {len(all_java_files)}")
    print(f"Analysis scope size: {len(scope_files)}")
    print(f"Fallback mode: {'yes' if used_fallback else 'no'}")
    print(f"Quality gate reasons: {quality_gate['reasons']}")
    for report_path in report_paths:
        print(f"Report written: {report_path}")

    if args.fail_on_quality_gate and quality_gate["status"] == "FAIL":
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
