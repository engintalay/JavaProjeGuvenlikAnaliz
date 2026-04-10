from __future__ import annotations

from pathlib import Path

from rules.security import analyze_security


def test_security_rules_cwe_mapping() -> None:
    source = "\n".join(
        [
            'Runtime.getRuntime().exec(cmd);',
            'stmt.executeQuery("SELECT * FROM users WHERE id=" + userId);',
            'String p = "../etc/passwd";',
            'Object obj = ois.readObject();',
        ]
    )
    findings = analyze_security(Path("Sample.java"), source)

    cwe_set = {finding.cwe_id for finding in findings}
    assert "CWE-78" in cwe_set
    assert "CWE-89" in cwe_set
    assert "CWE-22" in cwe_set
    assert "CWE-502" in cwe_set
