# cursor-agent

Standalone AI Agent with **Rules**, **Skills**, **Commands**, and a local **MCP server** for Cursor IDE.

Install once, embed into any repo with `cursor-agent init`.

## Quick Start

```bash
# Clone and install
git clone https://github.com/your-org/cursor-agent.git
cd cursor-agent
pip install -e .

# Initialize in any project
cd /path/to/your-project
cursor-agent init

# Start the MCP server
cursor-agent serve
```

## What Gets Installed

Running `cursor-agent init` creates the following in your target repo:

```
.cursor/
├── rules/
│   ├── api-standards.mdc      # API/HTTP coding standards
│   ├── pr-review.mdc          # PR review checklist
│   └── git-workflow.mdc       # Branch naming & commit conventions
├── skills/
│   └── code-review/
│       └── SKILL.md           # Automated code review instructions
├── commands/
│   └── review-pr.json         # /review-pr command shortcut
└── mcp.json                   # MCP client config (connects to local server)
```

## CLI Commands

### `cursor-agent init`

Copy rules, skills, and commands into the target repo and generate MCP config.

```bash
cursor-agent init              # Initialize in current directory
cursor-agent init --path /foo  # Initialize in a specific repo
cursor-agent init --force      # Overwrite existing files
```

### `cursor-agent update`

Re-copy templates from the agent repo (overwrites target files).

```bash
cursor-agent update
```

### `cursor-agent serve`

Start the local MCP server.

```bash
cursor-agent serve                  # stdio (default, for Cursor)
cursor-agent serve --transport sse  # SSE (for debugging, requires uvicorn)
cursor-agent serve --transport sse --port 9000
```

## MCP Tools

The server exposes these tools to Cursor:

| Tool | Description |
|------|-------------|
| `review_code` | Review a single file for bugs, style, and security issues |
| `review_pr_diff` | Review a unified diff (e.g. from a GitHub PR) |
| `review_branch` | Review all changes between two git refs |
| `analyze_snippet` | Analyze a code snippet string |
| `lint_file` | Run ESLint on a file |
| `shell_exec` | Execute a shell command |

## Extending

### Add Custom Rules

Create a new `.mdc` file in `cursor_agent/templates/rules/`:

```markdown
---
description: My custom rule
globs: "**/*.py"
alwaysApply: false
---

# My Rule

Your content here...
```

Then run `cursor-agent update` in your target repos.

### Add Custom Skills

Create a new directory in `cursor_agent/templates/skills/` with a `SKILL.md`:

```
cursor_agent/templates/skills/my-skill/
└── SKILL.md
```

### Add Custom MCP Tools

1. Add your logic in `cursor_agent/mcp/tools/custom.py`
2. Register the tool in `cursor_agent/mcp/server.py`:

```python
@mcp.tool()
def my_tool(param: str) -> dict:
    """Tool description shown in Cursor."""
    return my_custom_function(param)
```

3. Reinstall: `pip install -e .`

## Requirements

- Python 3.10+
- `click` (CLI framework)
- `mcp` (Model Context Protocol SDK)
- `gitpython` (git diff analysis)

## License

MIT
