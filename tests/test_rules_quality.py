from __future__ import annotations

from pathlib import Path

from rules.reliability import analyze_reliability
from rules.smells import analyze_smells


def test_reliability_rules_detect_loop_and_condition_issues() -> None:
    source = """
public class Sample {
    public void run(boolean ok) {
        if (ok = true) {
            System.out.println("x");
        }
        while (true) {
            continue;
        }
        try {
            int a = 1;
        } catch (Exception e) {
        }
    }
}
"""
    findings = analyze_reliability(Path("Sample.java"), source)
    rule_ids = {item.rule_id for item in findings}
    assert "REL-001" in rule_ids
    assert "REL-002" in rule_ids
    assert "REL-003" in rule_ids


def test_smell_rules_detect_variable_and_continue_smells() -> None:
    source = """
public class Sample {
    public void run() {
        int x = 9;
        x = x;
        for (int i = 0; i < 10; i++) {
            if (i == 2) continue;
            if (i == 4) continue;
            if (i == 6) continue;
        }
    }
}
"""
    findings = analyze_smells(Path("Sample.java"), source)
    rule_ids = {item.rule_id for item in findings}
    assert "SMELL-001" in rule_ids
    assert "SMELL-002" in rule_ids
    assert "SMELL-004" in rule_ids
