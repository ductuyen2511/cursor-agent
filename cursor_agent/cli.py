"""CLI entry point for cursor-agent: init, serve, update."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import click

TEMPLATES_DIR = Path(__file__).parent / "templates"

MCP_CONFIG = {
    "mcpServers": {
        "cursor-agent": {
            "command": "cursor-agent",
            "args": ["serve"],
            "transport": "stdio",
        }
    }
}

INIT_DIRS = {
    "rules": ".cursor/rules",
    "skills": ".cursor/skills",
    "commands": ".cursor/commands",
}


def _find_repo_root(start: Path) -> Path:
    """Walk upward to find the closest directory containing .git."""
    current = start.resolve()
    while current != current.parent:
        if (current / ".git").exists():
            return current
        current = current.parent
    return start.resolve()


def _copy_templates(target_root: Path, force: bool = False) -> list[str]:
    """Copy template files into the target repo's .cursor/ directory.

    Returns a list of relative paths that were written.
    """
    written: list[str] = []

    for template_subdir, dest_rel in INIT_DIRS.items():
        src = TEMPLATES_DIR / template_subdir
        if not src.exists():
            continue

        dest = target_root / dest_rel
        dest.mkdir(parents=True, exist_ok=True)

        for src_file in src.rglob("*"):
            if not src_file.is_file():
                continue
            relative = src_file.relative_to(src)
            dest_file = dest / relative
            if dest_file.exists() and not force:
                click.echo(f"  skip (exists): {dest_file.relative_to(target_root)}")
                continue
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dest_file)
            written.append(str(dest_file.relative_to(target_root)))

    return written


def _write_mcp_config(target_root: Path, force: bool = False) -> bool:
    """Generate .cursor/mcp.json in the target repo."""
    mcp_json = target_root / ".cursor" / "mcp.json"

    if mcp_json.exists() and not force:
        existing = json.loads(mcp_json.read_text(encoding="utf-8"))
        servers = existing.setdefault("mcpServers", {})
        if "cursor-agent" in servers:
            click.echo(f"  skip (exists): {mcp_json.relative_to(target_root)}")
            return False
        servers["cursor-agent"] = MCP_CONFIG["mcpServers"]["cursor-agent"]
        mcp_json.write_text(
            json.dumps(existing, indent=2) + "\n", encoding="utf-8"
        )
    else:
        mcp_json.parent.mkdir(parents=True, exist_ok=True)
        mcp_json.write_text(
            json.dumps(MCP_CONFIG, indent=2) + "\n", encoding="utf-8"
        )

    return True


@click.group()
@click.version_option(package_name="cursor-agent")
def main():
    """cursor-agent -- Embed AI agent rules, skills, commands and MCP tools into any repo."""


@main.command()
@click.option("--force", is_flag=True, help="Overwrite existing files.")
@click.option(
    "--path",
    type=click.Path(exists=True, file_okay=False),
    default=".",
    help="Target repo path (defaults to current directory).",
)
def init(force: bool, path: str):
    """Initialize cursor-agent in a target repository.

    Copies rules, skills, and commands into .cursor/ and generates mcp.json.
    """
    target = _find_repo_root(Path(path))
    click.echo(f"Initializing cursor-agent in {target}\n")

    click.echo("Copying templates...")
    written = _copy_templates(target, force=force)
    for f in written:
        click.echo(f"  + {f}")

    click.echo("\nGenerating MCP config...")
    if _write_mcp_config(target, force=force):
        click.echo(f"  + .cursor/mcp.json")

    click.echo(
        "\nDone! Start the MCP server with:\n"
        "  cursor-agent serve\n"
    )


@main.command()
@click.option("--force", is_flag=True, help="Overwrite existing files.")
@click.option(
    "--path",
    type=click.Path(exists=True, file_okay=False),
    default=".",
    help="Target repo path (defaults to current directory).",
)
def update(force: bool, path: str):
    """Update templates in an already-initialized repository."""
    target = _find_repo_root(Path(path))
    click.echo(f"Updating cursor-agent templates in {target}\n")

    written = _copy_templates(target, force=True)
    if written:
        for f in written:
            click.echo(f"  + {f}")
    else:
        click.echo("  All files already up to date.")

    click.echo("\nUpdate complete.")


@main.command()
@click.option("--transport", type=click.Choice(["stdio", "sse"]), default="stdio")
@click.option("--port", type=int, default=8080, help="Port for SSE transport.")
def serve(transport: str, port: int):
    """Start the cursor-agent MCP server."""
    click.echo(f"Starting MCP server ({transport})...")

    from cursor_agent.mcp.server import create_server

    server = create_server()

    if transport == "stdio":
        import asyncio
        from mcp.server.stdio import stdio_server

        async def _run_stdio():
            async with stdio_server() as (read_stream, write_stream):
                await server.run(
                    read_stream,
                    write_stream,
                    server.create_initialization_options(),
                )

        asyncio.run(_run_stdio())
    else:
        try:
            from mcp.server.sse import SseServerTransport
            from starlette.applications import Starlette
            from starlette.routing import Route, Mount
            import uvicorn

            sse = SseServerTransport("/messages/")

            async def handle_sse(request):
                async with sse.connect_sse(
                    request.scope, request.receive, request._send
                ) as streams:
                    await server.run(
                        streams[0],
                        streams[1],
                        server.create_initialization_options(),
                    )

            app = Starlette(
                routes=[
                    Route("/sse", endpoint=handle_sse),
                    Mount("/messages/", app=sse.handle_post_message),
                ]
            )
            uvicorn.run(app, host="0.0.0.0", port=port)
        except ImportError:
            click.echo(
                "SSE transport requires extra dependencies: pip install uvicorn starlette",
                err=True,
            )
            sys.exit(1)


if __name__ == "__main__":
    main()
