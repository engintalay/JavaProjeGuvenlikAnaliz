from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass(slots=True)
class Finding:
    file: str
    line: int
    rule_id: str
    cwe_id: str
    severity: str
    title: str
    description: str
    evidence: str

    def to_dict(self) -> dict[str, str | int]:
        return asdict(self)


def _find_lines(source: str, needle: str) -> list[tuple[int, str]]:
    matches: list[tuple[int, str]] = []
    for index, line in enumerate(source.splitlines(), start=1):
        if needle in line:
            matches.append((index, line.strip()))
    return matches


def analyze_security(path: Path, source: str) -> list[Finding]:
    findings: list[Finding] = []
    file_str = str(path)

    for line_no, line in _find_lines(source, "Runtime.getRuntime().exec("):
        findings.append(
            Finding(
                file=file_str,
                line=line_no,
                rule_id="SEC-001",
                cwe_id="CWE-78",
                severity="high",
                title="Potential Command Injection",
                description="Runtime command execution can allow command injection with untrusted input.",
                evidence=line,
            )
        )

    sql_needles = ["executeQuery(", "executeUpdate(", "prepareStatement("]
    if any(needle in source for needle in sql_needles):
        for index, line in enumerate(source.splitlines(), start=1):
            if any(token in line for token in sql_needles) and "+" in line:
                findings.append(
                    Finding(
                        file=file_str,
                        line=index,
                        rule_id="SEC-002",
                        cwe_id="CWE-89",
                        severity="high",
                        title="Potential SQL Injection",
                        description="SQL query appears to be built with string concatenation.",
                        evidence=line.strip(),
                    )
                )

    for line_no, line in _find_lines(source, "../") + _find_lines(source, "..\\"):
        findings.append(
            Finding(
                file=file_str,
                line=line_no,
                rule_id="SEC-003",
                cwe_id="CWE-22",
                severity="medium",
                title="Potential Path Traversal",
                description="User-controllable path fragments may allow directory traversal.",
                evidence=line,
            )
        )

    has_object_input_stream = "ObjectInputStream" in source
    has_read_object = "readObject(" in source
    if has_object_input_stream and has_read_object:
        for line_no, line in _find_lines(source, "readObject("):
            findings.append(
                Finding(
                    file=file_str,
                    line=line_no,
                    rule_id="SEC-004",
                    cwe_id="CWE-502",
                    severity="high",
                    title="Potential Unsafe Deserialization",
                    description="Deserializing untrusted data may lead to code execution.",
                    evidence=line,
                )
            )

    return findings
