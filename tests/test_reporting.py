from __future__ import annotations

import json

from reporting.output import write_reports


def test_reporting_schema(tmp_path) -> None:
    findings = [
        {
            "file": "Sample.java",
            "line": 10,
            "rule_id": "SEC-001",
            "cwe_id": "CWE-78",
            "severity": "high",
            "title": "Potential Command Injection",
            "description": "desc",
            "evidence": "Runtime.getRuntime().exec(cmd)",
        }
    ]
    parse_errors = [{"file": "Broken.java", "error": "parse failed"}]

    report_paths = write_reports(
        findings,
        parse_errors,
        tmp_path,
        "json",
        scanned_files=["Sample.java", "Broken.java"],
    )
    assert len(report_paths) == 1

    payload = json.loads(report_paths[0].read_text(encoding="utf-8"))
    assert "summary" in payload
    assert "quality_gate" in payload
    assert "findings" in payload
    assert payload["summary"]["total_findings"] == 1
    assert payload["summary"]["total_scanned_files"] == 2
    assert payload["summary"]["files_with_findings"] == 1
    assert payload["summary"]["files_with_parse_errors"] == 1
    assert len(payload["files"]) == 2
    assert payload["findings"][0]["cwe_id"] == "CWE-78"
    assert payload["quality_gate"]["status"] == "FAIL"
