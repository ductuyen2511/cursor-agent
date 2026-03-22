"""Custom MCP tools template.

Add your own tools here by defining functions and registering them
in server.py via @mcp.tool().

Example
-------
In this file, define your logic::

    def my_custom_action(param: str) -> str:
        # your implementation
        return result

Then in server.py, register it::

    @mcp.tool()
    def my_tool(param: str) -> str:
        \"\"\"Description shown in MCP tool listing.\"\"\"
        return my_custom_action(param)
"""

from __future__ import annotations

import subprocess
from typing import Any


def run_shell(command: str, cwd: str = ".") -> dict[str, Any]:
    """Execute a shell command and return its output.

    Use with caution -- this is a template for building
    domain-specific tools (e.g., run linters, run tests).
    """
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
        cwd=cwd,
        timeout=60,
    )
    return {
        "exit_code": result.returncode,
        "stdout": result.stdout[-4000:] if result.stdout else "",
        "stderr": result.stderr[-2000:] if result.stderr else "",
    }


def run_linter(file_path: str, cwd: str = ".") -> dict[str, Any]:
    """Run ESLint on a file and return findings (example custom tool)."""
    return run_shell(f"npx eslint --format json {file_path}", cwd=cwd)
