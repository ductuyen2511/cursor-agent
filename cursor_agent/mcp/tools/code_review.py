"""Code review MCP tools -- review_code and review_pr."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any


SEVERITY_CHECKS: list[dict[str, Any]] = [
    {
        "severity": "Bug",
        "pattern": r"\bcatch\s*\(.*?\)\s*\{\s*\}",
        "message": "Empty catch block swallows errors silently.",
    },
    {
        "severity": "Bug",
        "pattern": r"console\.log\(.+(?:error|err|Error).*\)",
        "message": "Error is logged but not re-thrown. Callers won't know the operation failed.",
    },
    {
        "severity": "Style",
        "pattern": r"\bvar\s+",
        "message": "Prefer `const` (or `let` if reassigned) over `var`.",
    },
    {
        "severity": "Security",
        "pattern": r"(?:password|secret|token|api_key)\s*=\s*['\"]",
        "message": "Possible hardcoded secret detected.",
    },
    {
        "severity": "Improvement",
        "pattern": r"new Promise\(",
        "message": "Consider whether this could use async/await instead of raw Promise construction.",
    },
    {
        "severity": "Bug",
        "pattern": r"try\s*\{[^}]*return\s+\w+\([^)]*\)\s*;?\s*\}\s*catch",
        "message": "try/catch wraps a returned Promise but won't catch its rejection. Use `await` or remove the try/catch.",
    },
]


def analyze_code(source: str, filename: str = "<input>") -> list[dict[str, Any]]:
    """Run static checks against source code and return findings."""
    findings: list[dict[str, Any]] = []
    lines = source.splitlines()

    for check in SEVERITY_CHECKS:
        pattern = re.compile(check["pattern"])
        for lineno, line in enumerate(lines, start=1):
            if pattern.search(line):
                findings.append(
                    {
                        "file": filename,
                        "line": lineno,
                        "severity": check["severity"],
                        "message": check["message"],
                        "content": line.strip(),
                    }
                )

    if lines and not source.endswith("\n"):
        findings.append(
            {
                "file": filename,
                "line": len(lines),
                "severity": "Nitpick",
                "message": "Missing trailing newline at end of file.",
                "content": lines[-1].strip(),
            }
        )

    return findings


def review_file(file_path: str) -> dict[str, Any]:
    """Review a single file on disk."""
    path = Path(file_path)
    if not path.is_file():
        return {"error": f"File not found: {file_path}"}

    source = path.read_text(encoding="utf-8", errors="replace")
    findings = analyze_code(source, filename=str(path.name))

    return {
        "file": file_path,
        "total_findings": len(findings),
        "findings": findings,
    }


def review_diff(diff_text: str) -> dict[str, Any]:
    """Review a unified diff (e.g. from a PR)."""
    all_findings: list[dict[str, Any]] = []

    current_file: str | None = None
    current_lines: list[str] = []

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            if current_file and current_lines:
                all_findings.extend(
                    analyze_code("\n".join(current_lines), filename=current_file)
                )
            current_file = line[6:]
            current_lines = []
        elif line.startswith("+") and not line.startswith("+++"):
            current_lines.append(line[1:])

    if current_file and current_lines:
        all_findings.extend(
            analyze_code("\n".join(current_lines), filename=current_file)
        )

    return {
        "total_findings": len(all_findings),
        "findings": all_findings,
    }


def get_git_diff(base: str = "main", head: str = "HEAD", cwd: str = ".") -> str:
    """Run git diff and return the output."""
    result = subprocess.run(
        ["git", "diff", f"{base}...{head}"],
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    return result.stdout
