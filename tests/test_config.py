import json
from pathlib import Path

import pytest

from cairn.prompts import complete_config

SPECS = Path(__file__).parent / "specs"


@pytest.mark.parametrize("spec", sorted(SPECS.glob("*.json")), ids=lambda p: p.stem)
def test_specs_complete(spec):
    config = complete_config(json.loads(spec.read_text()))
    assert config["project_slug"] and config["package_name"].isidentifier()


def test_rejects_unknown_type():
    with pytest.raises(ValueError):
        complete_config({"project_type": "data-connector", "project_name": "x"})


def test_rejects_bad_tool_name():
    with pytest.raises(ValueError):
        complete_config({"project_type": "api-integration", "project_name": "x",
                         "tools": [{"name": "Bad-Name"}]})
