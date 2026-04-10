from __future__ import annotations

import re
from pathlib import Path

from rules.security import Finding


def _line_finding(
    path: Path,
    line_no: int,
    rule_id: str,
    severity: str,
    title: str,
    description: str,
    evidence: str,
) -> Finding:
    return Finding(
        file=str(path),
        line=line_no,
        rule_id=rule_id,
        cwe_id="-",
        severity=severity,
        title=title,
        description=description,
        evidence=evidence.strip(),
    )


def analyze_smells(path: Path, source: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = source.splitlines()

    self_assign_re = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\1\s*;")
    magic_number_re = re.compile(r"=\s*(-?\d+)\s*;")
    method_start_re = re.compile(r"\b(public|private|protected)\b[^{;]*\([^\)]*\)\s*\{")

    for idx, line in enumerate(lines, start=1):
        if self_assign_re.search(line):
            findings.append(
                _line_finding(
                    path,
                    idx,
                    "SMELL-001",
                    "low",
                    "Self Assignment",
                    "Assigning a variable to itself is usually a bug or dead code.",
                    line,
                )
            )

        magic_match = magic_number_re.search(line)
        if magic_match and "final" not in line:
            value = int(magic_match.group(1))
            if value not in {-1, 0, 1}:
                findings.append(
                    _line_finding(
                        path,
                        idx,
                        "SMELL-002",
                        "low",
                        "Magic Number",
                        "Use a named constant instead of hard-coded numeric literals.",
                        line,
                    )
                )

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if method_start_re.search(line):
            start = idx
            brace_balance = line.count("{") - line.count("}")
            idx += 1
            while idx < len(lines) and brace_balance > 0:
                brace_balance += lines[idx].count("{")
                brace_balance -= lines[idx].count("}")
                idx += 1

            method_len = idx - start
            method_lines = lines[start:idx]
            continue_count = sum(1 for item in method_lines if "continue;" in item)

            if method_len > 80:
                findings.append(
                    _line_finding(
                        path,
                        start + 1,
                        "SMELL-003",
                        "medium",
                        "Long Method",
                        "Method length exceeds 80 lines; consider refactoring into smaller units.",
                        lines[start],
                    )
                )

            if continue_count >= 3:
                findings.append(
                    _line_finding(
                        path,
                        start + 1,
                        "SMELL-004",
                        "medium",
                        "Excessive Continue Usage",
                        "Multiple continue statements in one method reduce readability and maintainability.",
                        lines[start],
                    )
                )
            continue

        idx += 1

    return findings
