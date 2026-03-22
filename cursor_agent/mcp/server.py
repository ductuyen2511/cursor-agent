"""MCP server exposing code review and custom tools via FastMCP."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from cursor_agent.mcp.tools.code_review import (
    analyze_code,
    review_diff,
    review_file,
    get_git_diff,
)
from cursor_agent.mcp.tools.custom import run_linter, run_shell


def create_server() -> FastMCP:
    """Build and return a configured FastMCP server instance."""

    mcp = FastMCP(
        "cursor-agent",
        version="0.1.0",
    )

    # -- Code review tools ------------------------------------------------

    @mcp.tool()
    def review_code(file_path: str) -> dict:
        """Review a single source file for bugs, style issues, and security concerns.

        Args:
            file_path: Absolute or relative path to the file to review.

        Returns:
            Dict with 'file', 'total_findings', and a list of 'findings'.
        """
        return review_file(file_path)

    @mcp.tool()
    def review_pr_diff(diff: str) -> dict:
        """Review a unified diff (e.g. from a GitHub PR) for code issues.

        Args:
            diff: The full unified diff text.

        Returns:
            Dict with 'total_findings' and a list of 'findings' across all files.
        """
        return review_diff(diff)

    @mcp.tool()
    def review_branch(
        base: str = "main",
        head: str = "HEAD",
        cwd: str = ".",
    ) -> dict:
        """Review all changes between two git refs.

        Args:
            base: Base branch or commit (default: main).
            head: Head branch or commit (default: HEAD).
            cwd: Working directory of the git repository.

        Returns:
            Dict with 'total_findings' and 'findings'.
        """
        diff_text = get_git_diff(base=base, head=head, cwd=cwd)
        if not diff_text.strip():
            return {"total_findings": 0, "findings": [], "note": "No diff found."}
        return review_diff(diff_text)

    @mcp.tool()
    def analyze_snippet(source: str, filename: str = "<snippet>") -> dict:
        """Analyze a code snippet for common issues.

        Args:
            source: The source code string to analyze.
            filename: Optional filename for context in results.

        Returns:
            Dict with 'total_findings' and 'findings'.
        """
        findings = analyze_code(source, filename=filename)
        return {"total_findings": len(findings), "findings": findings}

    # -- Custom tools -----------------------------------------------------

    @mcp.tool()
    def lint_file(file_path: str, cwd: str = ".") -> dict:
        """Run ESLint on a file and return linting results.

        Args:
            file_path: Path to the file to lint.
            cwd: Working directory for running the linter.

        Returns:
            Dict with 'exit_code', 'stdout', and 'stderr'.
        """
        return run_linter(file_path, cwd=cwd)

    @mcp.tool()
    def shell_exec(command: str, cwd: str = ".") -> dict:
        """Execute a shell command and return its output.

        Args:
            command: The shell command to run.
            cwd: Working directory.

        Returns:
            Dict with 'exit_code', 'stdout', and 'stderr'.
        """
        return run_shell(command, cwd=cwd)

    return mcp
