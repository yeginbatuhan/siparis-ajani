import json
import os
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from siparis_ajani.api import app

pytestmark = pytest.mark.skipif(os.environ.get("AGENT_TESTS") != "1", reason="yerel modelle çalışır: AGENT_TESTS=1")

CASES = json.loads((Path(__file__).resolve().parents[1] / "docs" / "demo-check.json").read_text(encoding="utf-8"))
GLUED_MASK = re.compile(r"(?<![\[\w])\[[A-ZÇĞİÖŞÜ]+(?:_\d+)?\](?=[0-9A-Za-zÇĞİÖŞÜçğıöşü])|(?<=[0-9A-Za-zÇĞİÖŞÜçğıöşü])\[[A-ZÇĞİÖŞÜ]+(?:_\d+)?\](?![\w])")


def dig(data, path):
    for part in path.split("."):
        data = data.get(part) if isinstance(data, dict) else None
    return data


def as_text(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_demo_gives_known_answer(case):
    response = TestClient(app).post(f"/api/{case['endpoint']}", json=case["json"])
    assert response.status_code == 200, response.text
    data = response.json()
    visible = as_text({key: value for key, value in data.items() if key not in ("image", "covered")})
    assert not GLUED_MASK.search(visible), visible
    for rule in case["expect"]:
        value = as_text(dig(data, rule["path"]))
        if "equals" in rule:
            assert dig(data, rule["path"]) == rule["equals"], (rule, value)
        if "contains" in rule:
            assert rule["contains"] in value, (rule, value)
        if "not_contains" in rule:
            assert rule["not_contains"] not in value, (rule, value)
