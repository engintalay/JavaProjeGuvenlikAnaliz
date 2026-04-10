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


def _extract_block(lines: list[str], start_index: int) -> tuple[list[str], int]:
    block: list[str] = []
    brace_balance = 0
    end_index = start_index

    for idx in range(start_index, len(lines)):
        line = lines[idx]
        block.append(line)
        brace_balance += line.count("{")
        brace_balance -= line.count("}")
        end_index = idx
        if brace_balance <= 0 and idx > start_index:
            break

    return block, end_index


def analyze_reliability(path: Path, source: str) -> list[Finding]:
    findings: list[Finding] = []
    lines = source.splitlines()

    condition_assign_re = re.compile(r"\b(if|while)\s*\(([^\)]*)\)")

    for idx, line in enumerate(lines, start=1):
        match = condition_assign_re.search(line)
        if match:
            condition_expr = match.group(2)
            has_assignment = re.search(r"[^=!<>]=[^=]", condition_expr) is not None
            if not has_assignment:
                continue
            findings.append(
                _line_finding(
                    path,
                    idx,
                    "REL-001",
                    "medium",
                    "Assignment Used in Condition",
                    "Assignment inside if/while/for conditions can be a logic bug.",
                    line,
                )
            )

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if re.search(r"\bwhile\s*\(\s*true\s*\)", line):
            block, end_idx = _extract_block(lines, idx)
            has_continue = any("continue;" in item for item in block)
            has_break_or_return = any(("break;" in item) or ("return" in item) for item in block)
            if has_continue and not has_break_or_return:
                findings.append(
                    _line_finding(
                        path,
                        idx + 1,
                        "REL-002",
                        "high",
                        "Potential Endless Continue Loop",
                        "while(true) loop with continue and no break/return may never terminate.",
                        line,
                    )
                )
            idx = end_idx + 1
            continue
        idx += 1

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if "catch" in line:
            catch_start = idx
            catch_pos = line.find("catch")
            after_catch = line[catch_pos:]
            brace_balance = after_catch.count("{") - after_catch.count("}")

            if brace_balance <= 0:
                idx += 1
                continue

            block_lines: list[str] = [line]
            end_idx = idx + 1
            while end_idx < len(lines) and brace_balance > 0:
                brace_balance += lines[end_idx].count("{")
                brace_balance -= lines[end_idx].count("}")
                block_lines.append(lines[end_idx])
                end_idx += 1

            block_content = "\n".join(block_lines[1:-1]).strip() if len(block_lines) > 1 else ""
            if len(block_lines) == 1:
                parts = after_catch.split("{", 1)
                if len(parts) > 1:
                    block_content = parts[1].split("}", 1)[0].strip()

            has_action = any(
                kw in block_content
                for kw in ["throw", "return", "System.out", "System.err", "System.in", "logger", ".log("]
            )

            if not block_content or (block_content and not has_action):
                findings.append(
                    _line_finding(
                        path,
                        catch_start + 1,
                        "REL-003",
                        "medium",
                        "Empty Catch Block",
                        "Swallowing exceptions hides failures and complicates debugging.",
                        line,
                    )
                )

            idx = end_idx
            continue

        idx += 1

    return findings
