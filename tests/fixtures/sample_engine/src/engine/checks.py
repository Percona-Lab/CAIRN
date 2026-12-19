from pathlib import Path
import asyncio

DEFAULT_DIR = Path(".")

def list_checks() -> list[str]:
    """List the available checks."""
    return ["a", "b"]

def run_check(name: str, level: int = 1, strict: bool = False, base: Path = DEFAULT_DIR, *extra, **opts) -> dict:
    """Run one check by name."""
    return {"name": name, "level": level, "strict": strict}

async def slow_check(name: str, tags: list[str] | None = None) -> str:
    """An async check."""
    await asyncio.sleep(0)
    return f"slow {name} {tags}"

def _private(): pass
