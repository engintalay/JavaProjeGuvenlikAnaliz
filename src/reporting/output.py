from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


def evaluate_quality_gate(
    findings: list[dict[str, str | int]], parse_errors: list[dict[str, str]]
) -> dict[str, str | dict[str, int]]:
    severity_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    for finding in findings:
        sev = str(finding.get("severity", "low")).lower()
        if sev in severity_counts:
            severity_counts[sev] += 1

    fail_reasons: list[str] = []
    if severity_counts["critical"] > 0:
        fail_reasons.append("critical findings present")
    if severity_counts["high"] > 0:
        fail_reasons.append("high findings present")
    if len(parse_errors) > 0:
        fail_reasons.append("parse errors present")

    security_rating = "A"
    if severity_counts["critical"] > 0:
        security_rating = "E"
    elif severity_counts["high"] > 0:
        security_rating = "D"
    elif severity_counts["medium"] > 5:
        security_rating = "C"
    elif severity_counts["medium"] > 0:
        security_rating = "B"

    reliability_rating = "A" if len(parse_errors) == 0 else "C"

    return {
        "status": "FAIL" if fail_reasons else "PASS",
        "reasons": ", ".join(fail_reasons) if fail_reasons else "none",
        "severity_counts": severity_counts,
        "ratings": {
            "security": security_rating,
            "reliability": reliability_rating,
        },
    }


def _build_file_details(
    scanned_files: list[str],
    findings: list[dict[str, str | int]],
    parse_errors: list[dict[str, str]],
) -> list[dict[str, object]]:
    parse_error_map = {str(item.get("file", "")): str(item.get("error", "")) for item in parse_errors}

    grouped_findings: dict[str, list[dict[str, str | int]]] = {}
    for finding in findings:
        file_path = str(finding.get("file", ""))
        grouped_findings.setdefault(file_path, []).append(finding)

    all_files = sorted(set(scanned_files) | set(grouped_findings.keys()) | set(parse_error_map.keys()))
    details: list[dict[str, object]] = []

    for file_path in all_files:
        file_findings = grouped_findings.get(file_path, [])
        sev_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
        for finding in file_findings:
            sev = str(finding.get("severity", "low")).lower()
            if sev in sev_counts:
                sev_counts[sev] += 1

        parse_error = parse_error_map.get(file_path)
        details.append(
            {
                "file": file_path,
                "status": "error" if parse_error else "parsed",
                "parse_error": parse_error,
                "finding_count": len(file_findings),
                "severity_counts": sev_counts,
                "findings": file_findings,
            }
        )

    return details


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _render_text(payload: dict[str, object]) -> str:
    summary = payload["summary"]
    gate = payload["quality_gate"]
    file_details = payload["files"]

    lines: list[str] = []
    lines.append("# Java Guvenlik Analiz Raporu")
    lines.append("")
    lines.append(f"Toplam bulgu: {summary['total_findings']}")
    lines.append(f"Parse hatasi: {summary['total_parse_errors']}")
    lines.append(f"Taranan dosya: {summary['total_scanned_files']}")
    lines.append(f"Bulgu olan dosya: {summary['files_with_findings']}")
    lines.append(f"Parse hatali dosya: {summary['files_with_parse_errors']}")
    lines.append(f"Quality Gate: {gate['status']}")
    lines.append(f"Rating(Security): {gate['ratings']['security']}")
    lines.append(f"Rating(Reliability): {gate['ratings']['reliability']}")
    lines.append(f"Gate reasons: {gate['reasons']}")
    lines.append("")

    lines.append("## Dosya Bazli Detay")
    lines.append("")

    for item in file_details:
        file_path = item["file"]
        status = item["status"]
        finding_count = item["finding_count"]
        sev_counts = item["severity_counts"]
        parse_error = item["parse_error"]
        lines.append(f"- {file_path}")
        lines.append(f"  Durum: {status}")
        lines.append(f"  Bulgu sayisi: {finding_count}")
        lines.append(
            "  Siddet dagilimi: "
            f"critical={sev_counts['critical']}, high={sev_counts['high']}, "
            f"medium={sev_counts['medium']}, low={sev_counts['low']}"
        )
        if parse_error:
            lines.append(f"  Parse error: {parse_error}")
        item_findings = item["findings"]
        for finding in item_findings:
            lines.append(
                f"  - [{finding['severity']}] {finding['rule_id']} {finding['cwe_id']} line {finding['line']}"
            )
            lines.append(f"    Aciklama: {finding['description']}")
            lines.append(f"    Kanit: {finding['evidence']}")

    return "\n".join(lines) + "\n"


def write_reports(
    findings: list[dict[str, str | int]],
    parse_errors: list[dict[str, str]],
    output_dir: Path,
    report_format: str,
    scanned_files: list[str] | None = None,
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = _timestamp()
    written: list[Path] = []
    scanned = scanned_files or []
    file_details = _build_file_details(scanned, findings, parse_errors)
    quality_gate = evaluate_quality_gate(findings, parse_errors)

    payload = {
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "total_findings": len(findings),
            "total_parse_errors": len(parse_errors),
            "total_scanned_files": len(scanned),
            "files_with_findings": sum(1 for item in file_details if item["finding_count"] > 0),
            "files_with_parse_errors": sum(1 for item in file_details if item["parse_error"]),
        },
        "quality_gate": quality_gate,
        "scanned_files": scanned,
        "files": file_details,
        "findings": findings,
        "parse_errors": parse_errors,
    }

    if report_format in {"json", "all"}:
        path = output_dir / f"report_{stamp}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        written.append(path)

    if report_format in {"txt", "md", "all"}:
        ext = "md" if report_format == "md" else "txt"
        if report_format == "all":
            ext = "txt"
        path = output_dir / f"report_{stamp}.{ext}"
        path.write_text(_render_text(payload), encoding="utf-8")
        written.append(path)

    return written


def print_terminal_summary(findings: list[dict[str, str | int]], parse_errors: list[dict[str, str]]) -> None:
    gate = evaluate_quality_gate(findings, parse_errors)
    print(f"Findings: {len(findings)}")
    print(f"Parse errors: {len(parse_errors)}")
    print(f"Quality gate: {gate['status']}")
