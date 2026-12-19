"""CAIRN CLI — scaffold production-ready MCP server projects."""

import json
import re
from pathlib import Path

import click

from cairn import __version__
from cairn.prompts import run_prompts, complete_config, error
from cairn.scaffold import scaffold
from cairn import add_server as _add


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


@main.command("add-server")
@click.argument("project_dir", type=click.Path(exists=True, file_okay=False), default=".")
@click.option("--from", "source", required=True, type=click.Path(exists=True, dir_okay=False),
              help="Python file whose functions become tools (read with ast, never run).")
@click.option("--functions", default="",
              help="Comma-separated function names. Default: every public top-level function.")
@click.option("--name", default=None, help="Server name (default: the project folder name).")
@click.option("--description", default=None, help="One line the model reads about this server.")
@click.option("--module", default=None, help="Import path of --from, if it cannot be inferred.")
@click.option("--out", default="mcp_server.py", help="Output file, relative to PROJECT_DIR.")
@click.option("--no-deps", is_flag=True, help="Do not run `uv add` for mcp and python-dotenv.")
@click.option("--force", is_flag=True, help="Overwrite an existing output file.")
def add_server(project_dir, source, functions, name, description, module, out, no_deps, force):
    """Add an MCP server to an existing Python project.

    Writes one mcp_server.py that wraps existing functions as MCP tools,
    adds mcp and python-dotenv with `uv add`, and adds a README section.
    """
    project = Path(project_dir).resolve()
    src = Path(source).resolve()
    out_path = project / out
    if out_path.exists() and not force:
        error(f"{out_path} exists. Use --force to overwrite.")
        raise SystemExit(1)
    try:
        wanted = [f.strip() for f in functions.split(",") if f.strip()] or None
        tools = _add.parse_functions(src, wanted)
        if module:
            mod, root = module, project
        else:
            mod, root = _add.module_name_for(project, src)
    except ValueError as e:
        error(str(e))
        raise SystemExit(2)
    if not tools:
        error(f"No public functions found in {src}.")
        raise SystemExit(2)
    name = name or project.name
    description = description or f"Tools from {mod}"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(_add.render_server(project, name, description, mod, root, tools))
    print(f"  wrote {out_path.relative_to(project)} with {len(tools)} tool(s): "
          + ", ".join(t.name for t in tools))
    for t in tools:
        for note in t.notes:
            print(f"    {t.name}: {note}")
    if not no_deps:
        print("  " + _add.add_dependencies(project))
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    print("  " + _add.add_readme(project, name, out_path.relative_to(project).as_posix(), slug))


if __name__ == "__main__":
    main()
