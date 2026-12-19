"""CAIRN CLI — scaffold production-ready MCP server projects."""

import json
from pathlib import Path

import click

from cairn import __version__
from cairn.prompts import run_prompts, complete_config, error
from cairn.scaffold import scaffold


@click.group()
@click.version_option(__version__, prog_name="cairn")
def main():
    """CAIRN — Create Any Integration, Run Naturally. Scaffold production-ready MCP servers."""
    pass


@main.command()
@click.option(
    "--output", "-o",
    type=click.Path(),
    default=None,
    help="Output directory (defaults to ./<project-slug>)",
)
@click.option(
    "--config", "config_file",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="JSON project spec. Skips all prompts (for CI and AI agents).",
)
def init(output: str | None, config_file: str | None):
    """Create a new MCP server project (interactive, or from --config)."""
    if config_file:
        try:
            config = complete_config(json.loads(Path(config_file).read_text()))
        except (ValueError, KeyError) as e:
            error(f"Invalid spec {config_file}: {e}")
            raise SystemExit(2)
    else:
        try:
            config = run_prompts()
        except (KeyboardInterrupt, SystemExit):
            print()
            raise SystemExit(1)

    output_dir = Path(output) if output else Path.cwd() / config["project_slug"]
    output_dir = output_dir.resolve()

    if output_dir.exists() and any(output_dir.iterdir()):
        error(f"Directory {output_dir} already exists and is not empty.")
        raise SystemExit(1)

    output_dir.mkdir(parents=True, exist_ok=True)
    scaffold(config, output_dir)


if __name__ == "__main__":
    main()
