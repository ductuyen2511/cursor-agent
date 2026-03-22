"""Tests for cursor-agent CLI init command."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from cursor_agent.cli import main


@pytest.fixture
def repo_dir(tmp_path: Path) -> Path:
    """Create a fake git repo directory."""
    (tmp_path / ".git").mkdir()
    return tmp_path


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


class TestInit:
    def test_creates_rules(self, runner: CliRunner, repo_dir: Path):
        result = runner.invoke(main, ["init", "--path", str(repo_dir)])
        assert result.exit_code == 0

        rules_dir = repo_dir / ".cursor" / "rules"
        assert rules_dir.exists()
        assert (rules_dir / "api-standards.mdc").is_file()
        assert (rules_dir / "pr-review.mdc").is_file()
        assert (rules_dir / "git-workflow.mdc").is_file()

    def test_creates_skills(self, runner: CliRunner, repo_dir: Path):
        result = runner.invoke(main, ["init", "--path", str(repo_dir)])
        assert result.exit_code == 0

        skill_file = repo_dir / ".cursor" / "skills" / "code-review" / "SKILL.md"
        assert skill_file.is_file()
        content = skill_file.read_text(encoding="utf-8")
        assert "Code Review Skill" in content

    def test_creates_commands(self, runner: CliRunner, repo_dir: Path):
        result = runner.invoke(main, ["init", "--path", str(repo_dir)])
        assert result.exit_code == 0

        cmd_file = repo_dir / ".cursor" / "commands" / "review-pr.json"
        assert cmd_file.is_file()
        data = json.loads(cmd_file.read_text(encoding="utf-8"))
        assert data["name"] == "review-pr"

    def test_creates_mcp_json(self, runner: CliRunner, repo_dir: Path):
        result = runner.invoke(main, ["init", "--path", str(repo_dir)])
        assert result.exit_code == 0

        mcp_json = repo_dir / ".cursor" / "mcp.json"
        assert mcp_json.is_file()
        config = json.loads(mcp_json.read_text(encoding="utf-8"))
        assert "cursor-agent" in config["mcpServers"]
        assert config["mcpServers"]["cursor-agent"]["command"] == "cursor-agent"

    def test_skip_existing_files(self, runner: CliRunner, repo_dir: Path):
        runner.invoke(main, ["init", "--path", str(repo_dir)])

        existing = repo_dir / ".cursor" / "rules" / "api-standards.mdc"
        original_content = existing.read_text(encoding="utf-8")
        existing.write_text("custom content", encoding="utf-8")

        result = runner.invoke(main, ["init", "--path", str(repo_dir)])
        assert result.exit_code == 0
        assert existing.read_text(encoding="utf-8") == "custom content"

    def test_force_overwrites(self, runner: CliRunner, repo_dir: Path):
        runner.invoke(main, ["init", "--path", str(repo_dir)])

        existing = repo_dir / ".cursor" / "rules" / "api-standards.mdc"
        existing.write_text("custom content", encoding="utf-8")

        result = runner.invoke(main, ["init", "--force", "--path", str(repo_dir)])
        assert result.exit_code == 0
        assert existing.read_text(encoding="utf-8") != "custom content"

    def test_mcp_json_merges_into_existing(self, runner: CliRunner, repo_dir: Path):
        mcp_json = repo_dir / ".cursor" / "mcp.json"
        mcp_json.parent.mkdir(parents=True, exist_ok=True)
        mcp_json.write_text(
            json.dumps({"mcpServers": {"other-server": {"command": "other"}}}),
            encoding="utf-8",
        )

        result = runner.invoke(main, ["init", "--path", str(repo_dir)])
        assert result.exit_code == 0

        config = json.loads(mcp_json.read_text(encoding="utf-8"))
        assert "other-server" in config["mcpServers"]
        assert "cursor-agent" in config["mcpServers"]


class TestUpdate:
    def test_update_overwrites(self, runner: CliRunner, repo_dir: Path):
        runner.invoke(main, ["init", "--path", str(repo_dir)])

        existing = repo_dir / ".cursor" / "rules" / "api-standards.mdc"
        existing.write_text("old content", encoding="utf-8")

        result = runner.invoke(main, ["update", "--path", str(repo_dir)])
        assert result.exit_code == 0
        assert existing.read_text(encoding="utf-8") != "old content"


class TestCodeReview:
    def test_analyze_code_finds_var(self):
        from cursor_agent.mcp.tools.code_review import analyze_code

        source = "var x = 1;\nconst y = 2;\n"
        findings = analyze_code(source, "test.js")
        severities = [f["severity"] for f in findings]
        assert "Style" in severities

    def test_analyze_code_finds_empty_catch(self):
        from cursor_agent.mcp.tools.code_review import analyze_code

        source = "try { foo(); } catch (e) {}\n"
        findings = analyze_code(source, "test.js")
        assert any(f["severity"] == "Bug" for f in findings)

    def test_analyze_code_detects_missing_newline(self):
        from cursor_agent.mcp.tools.code_review import analyze_code

        source = "const x = 1;"
        findings = analyze_code(source, "test.js")
        assert any(f["severity"] == "Nitpick" for f in findings)

    def test_review_diff(self):
        from cursor_agent.mcp.tools.code_review import review_diff

        diff = (
            "diff --git a/foo.js b/foo.js\n"
            "--- a/foo.js\n"
            "+++ b/foo.js\n"
            "@@ -1,1 +1,2 @@\n"
            "+var x = 1;\n"
            "+const y = 2;\n"
        )
        result = review_diff(diff)
        assert result["total_findings"] >= 1
