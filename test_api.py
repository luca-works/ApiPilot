# @Author : luca
import json
import re
from pathlib import Path
from threading import Thread

import allure
import pytest
import requests
import yaml
from jsonpath_ng import parse
from werkzeug.serving import make_server

from shop import create_app


def load_cases():
    cases = {}
    for path in sorted(Path(__file__).with_name("cases").glob("*.yaml")):
        for case in yaml.safe_load(path.read_text(encoding="utf-8")):
            name = case["name"]
            if name in cases or not case["steps"]:
                raise ValueError(f"Duplicate or empty scenario: {name}")
            cases[name] = case["steps"]
    if not cases:
        raise ValueError("No scenarios found")
    return cases


CASES = load_cases()


@pytest.fixture
def shop():
    with make_server("127.0.0.1", 0, create_app()) as server:
        thread = Thread(target=server.serve_forever, args=(0.02,))
        thread.start()
        try:
            with requests.Session() as client:
                client.trust_env = False
                yield client, f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def extract(body, expression):
    matches = parse(expression).find(body)
    assert len(matches) == 1, f"{expression}: expected one match, got {len(matches)}"
    return matches[0].value


def render(value, context):
    if isinstance(value, dict):
        return {k: render(v, context) for k, v in value.items()}
    if isinstance(value, list):
        return [render(v, context) for v in value]
    if isinstance(value, str):
        return re.sub(r"\{(\w+)\}", lambda m: str(context[m[1]]), value)
    return value


@allure.feature("Demo store")
@allure.title("{scenario}")
@pytest.mark.parametrize("scenario", CASES)
def test_api(scenario, shop):
    client, base = shop
    context = {}
    for raw in CASES[scenario]:
        step = render(raw, context)
        path = step["path"]
        assert path.startswith("/")
        with allure.step(f"{step['method']} {path}"):
            headers = {}
            if "token" in step:
                headers["Authorization"] = "Bearer " + step["token"]
            response = client.request(step["method"], base + path, headers=headers,
                                      json=step.get("json"), timeout=5, allow_redirects=False)
            assert response.status_code == step["status"], response.text[:500]
            body = response.json()
            allure.attach(json.dumps(body, indent=2), "Demo response", allure.attachment_type.JSON)
            for expr, expected in step.get("expect", {}).items():
                actual = extract(body, expr)
                assert type(actual) is type(expected) and actual == expected, expr
            for key, expr in step.get("save", {}).items():
                context[key] = extract(body, expr)
