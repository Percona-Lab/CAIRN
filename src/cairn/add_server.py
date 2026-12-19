"""Add an MCP server to an existing Python project.

Reads a module with ``ast`` (it is never imported or run), wraps the chosen
top-level functions as MCP tools, and writes one self-contained
``mcp_server.py`` that follows the CAIRN doctrine.
"""

from __future__ import annotations

import ast
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from cairn import __version__
from cairn.template_engine import create_env, render_template

# Annotations MCPServer can turn into a JSON schema without the source
# module's imports. Anything else is dropped (the argument becomes untyped).
_SAFE_NAMES = {
    "str", "int", "float", "bool", "list", "dict", "tuple", "set", "None",
    "Any", "Optional", "Union", "List", "Dict", "Literal",
}

DEPENDENCIES = ["mcp>=2.4,<3", "python-dotenv>=1.0,<2"]
README_MARKER = "<!-- cairn:mcp-server -->"


@dataclass
class Param:
    name: str
    annotation: str | None
    default: str | None  # source text of a literal default
    positional_only: bool = False


@dataclass
class ToolSpec:
    name: str
    doc: str
    is_async: bool
    params: list[Param] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def signature(self) -> str:
        parts = []
        for p in self.params:
            text = p.name + (f": {p.annotation}" if p.annotation else "")
            if p.default is not None:
                text += f" = {p.default}"
            parts.append(text)
        return ", ".join(parts)

    @property
    def call_args(self) -> str:
        pos = [p.name for p in self.params if p.positional_only]
        kw = [f"{p.name}={p.name}" for p in self.params if not p.positional_only]
        return ", ".join(pos + kw)


def _safe_annotation(node: ast.expr | None) -> str | None:
    if node is None:
        return None
    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    attrs = [n for n in ast.walk(node) if isinstance(n, ast.Attribute)]
    if attrs or not names <= _SAFE_NAMES:
        return None
    return ast.unparse(node)


def _literal(node: ast.expr) -> str | None:
    try:
        ast.literal_eval(node)
    except (ValueError, SyntaxError, TypeError):
        return None
    return ast.unparse(node)


def parse_functions(source_file: Path, wanted: list[str] | None) -> list[ToolSpec]:
    """Return a ToolSpec per wanted top-level function (all public ones if None)."""
    tree = ast.parse(source_file.read_text(), filename=str(source_file))
    found: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {
        node.name: node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    names = wanted or [n for n in found if not n.startswith("_")]
    missing = [n for n in names if n not in found]
    if missing:
        raise ValueError(f"not top-level functions in {source_file}: {', '.join(missing)}")

    specs = []
    for name in names:
        fn = found[name]
        spec = ToolSpec(
            name=name,
            doc=(ast.get_docstring(fn) or f"TODO: describe {name}.").replace('"""', "'''"),
            is_async=isinstance(fn, ast.AsyncFunctionDef),
        )
        a = fn.args
        if a.vararg or a.kwarg:
            spec.notes.append("*args/**kwargs are not passed through (MCP tools need named arguments)")
        positional = a.posonlyargs + a.args
        defaults = [None] * (len(positional) - len(a.defaults)) + list(a.defaults)
        pairs = list(zip(positional, defaults)) + list(zip(a.kwonlyargs, a.kw_defaults))
        for arg, default in pairs:
            if arg.arg in ("self", "cls"):
                raise ValueError(f"{name} looks like a method; wrap module-level functions only")
            if default is not None and _literal(default) is None:
                if arg in a.posonlyargs:
                    raise ValueError(f"{name}: positional-only '{arg.arg}' has a non-literal default")
                spec.notes.append(f"'{arg.arg}' keeps the function's own default (not a literal)")
                continue
            annotation = _safe_annotation(arg.annotation)
            if arg.annotation is not None and annotation is None:
                spec.notes.append(f"'{arg.arg}' annotation {ast.unparse(arg.annotation)!r} dropped")
            spec.params.append(Param(arg.arg, annotation,
                                     _literal(default) if default is not None else None,
                                     positional_only=arg in a.posonlyargs))
        # Python requires non-defaults first; keep the source order otherwise.
        spec.params.sort(key=lambda p: p.default is not None)
        specs.append(spec)
    return specs


def module_name_for(project_dir: Path, source_file: Path) -> tuple[str, Path]:
    """Return (dotted module name, sys.path root) for a file inside the project."""
    rel = source_file.resolve().relative_to(project_dir.resolve())
    parts = list(rel.with_suffix("").parts)
    root = project_dir
    if parts and parts[0] == "src":
        parts, root = parts[1:], project_dir / "src"
    if parts[-1] == "__init__":
        parts = parts[:-1]
    module = ".".join(parts)
    if not all(re.fullmatch(r"[A-Za-z_]\w*", p) for p in parts):
        raise ValueError(f"cannot import {rel} as a module; pass --module")
    return module, root


def render_server(project_dir: Path, name: str, description: str, module: str,
                  sys_path_root: Path, tools: list[ToolSpec]) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "mcp-server"
    root_rel = sys_path_root.resolve().relative_to(project_dir.resolve()).as_posix()
    context = {
        "cairn_version": __version__,
        "project_name": name,
        "project_slug": slug,
        "description": description,
        "module": module,
        "sys_path_root": "" if root_rel == "." else root_rel,
        "tools": tools,
        "project_dir_expr": "Path(__file__).resolve().parent",
    }
    return render_template(create_env(), "add-server/mcp_server.py.j2", context)


def add_dependencies(project_dir: Path) -> str:
    """Add runtime deps with `uv add`. Returns a message for the user."""
    pyproject = project_dir / "pyproject.toml"
    uv = shutil.which("uv")
    manual = "Add to your dependencies: " + ", ".join(f'"{d}"' for d in DEPENDENCIES)
    if not pyproject.is_file() or not uv:
        return manual
    result = subprocess.run([uv, "add", "--directory", str(project_dir), *DEPENDENCIES],
                            capture_output=True, text=True)
    if result.returncode != 0:
        return f"`uv add` failed ({result.stderr.strip().splitlines()[-1:]}). {manual}"
    return "Added " + ", ".join(DEPENDENCIES) + " to pyproject.toml with `uv add`."


def readme_section(name: str, server_rel: str, slug: str) -> str:
    return f"""
{README_MARKER}
## MCP server

`{server_rel}` exposes this project's functions as MCP tools. It follows
[CAIRN](https://github.com/Percona-Lab/CAIRN) (credentials, transports, client config).

```bash
uv run {server_rel}                 # stdio (what MCP clients launch)
uv run {server_rel} --http          # Streamable HTTP on 127.0.0.1:8000/mcp
uv run {server_rel} --new-token     # bearer token for --https, stored in .env (mode 600)
```

Register it with Claude Code (user scope; use absolute paths):

```bash
claude mcp add --scope user --env DOTENV_PATH=$PWD/.env --transport stdio {slug} -- \\
  $(command -v uv) run --directory $PWD {server_rel}
```
"""


def add_readme(project_dir: Path, name: str, server_rel: str, slug: str) -> str:
    readme = project_dir / "README.md"
    text = readme.read_text() if readme.exists() else f"# {name}\n"
    if README_MARKER in text:
        return "README.md already has an MCP server section; left as is."
    readme.write_text(text.rstrip("\n") + "\n" + readme_section(name, server_rel, slug))
    return "Added an 'MCP server' section to README.md."
