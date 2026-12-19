import textwrap
from pathlib import Path

import pytest

from cairn import add_server as a


def _write(tmp_path: Path, code: str) -> Path:
    f = tmp_path / "mod.py"
    f.write_text(textwrap.dedent(code))
    return f


def test_parses_public_functions_and_signatures(tmp_path):
    f = _write(tmp_path, '''
        from pathlib import Path
        X = Path(".")
        def a(name: str, n: int = 2, p: Path = X, *rest, **kw) -> dict:
            """Doc A."""
        async def b(x, /, tags: list[str] | None = None): ...
        def _hidden(): ...
    ''')
    tools = {t.name: t for t in a.parse_functions(f, None)}
    assert set(tools) == {"a", "b"}
    assert tools["a"].signature == "name: str, n: int = 2"
    assert tools["a"].call_args == "name=name, n=n"
    assert any("kwargs" in n for n in tools["a"].notes)
    assert tools["b"].is_async
    assert tools["b"].call_args == "x, tags=tags"
    assert tools["b"].signature == "x, tags: list[str] | None = None"


def test_unknown_annotation_is_dropped(tmp_path):
    f = _write(tmp_path, "import x\ndef f(v: x.Thing): ...\n")
    (tool,) = a.parse_functions(f, ["f"])
    assert tool.signature == "v"


def test_missing_function_and_methods_rejected(tmp_path):
    f = _write(tmp_path, "def f(self): ...\n")
    with pytest.raises(ValueError):
        a.parse_functions(f, ["nope"])
    with pytest.raises(ValueError):
        a.parse_functions(f, ["f"])


def test_module_name_src_layout(tmp_path):
    f = tmp_path / "src" / "pkg" / "mod.py"
    f.parent.mkdir(parents=True)
    f.write_text("")
    assert a.module_name_for(tmp_path, f) == ("pkg.mod", tmp_path / "src")


def test_render_server_compiles(tmp_path):
    f = _write(tmp_path, 'def f(name: str = "x") -> str:\n    """Say."""\n    return name\n')
    code = a.render_server(tmp_path, "Demo", "Demo tools", "mod", tmp_path, a.parse_functions(f, None))
    compile(code, "mcp_server.py", "exec")
    assert "@mcp.tool()" in code and "_target.f(name=name)" in code
