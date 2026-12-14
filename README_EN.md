<div align="center">
<img src="docs/logo.svg" width="84" alt="ApiPilot">
<h1>ApiPilot</h1>

[简体中文](README.md) · English · [CI](https://github.com/luca-works/ApiPilot/actions)

</div>

Write a complete HTTP scenario in YAML, from sign-in to order cancellation. Each Pytest case starts a fresh Flask shop on a random loopback port. Once dependencies are installed, tests run offline without credentials or a database.

## Quick start

Use Python 3.11 on macOS or Linux.

```bash
git clone https://github.com/luca-works/ApiPilot.git
cd ApiPilot
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Expect **25 passed** across authentication (7), products (9), cart updates (5) and orders (4). Run one workflow with `python run.py -k "create and cancel" -v`. Use `python run.py -x --tb=short` to stop at the first failure.

![Order lifecycle](docs/order.png)

## Write a scenario

Save this as `cases/profile.yaml` and run `python run.py -k MyProfile`.

```yaml
- name: MyProfile
  steps:
    - method: POST
      path: /login
      json: {name: demo, pin: "0000"}
      status: 200
      save: {session: "$.token"}
    - method: GET
      path: /me
      token: "{session}"
      status: 200
      expect: {"$.name": demo}
```

Each file contains a list of uniquely named scenarios with nonempty steps. Each step requires a method, a relative path starting with / and an integer status. Optional fields include a JSON body (json), a bearer credential (token), JSONPath checks (expect) and captures (save).

Each expression must select exactly one value. Checks compare both type and value. Captures such as `$.items[0].id` can be inserted as text into later steps in the same scenario. If a variable is missing, check its spelling and the order of steps. See [the suite](cases/store.yaml) for more examples.

## Reports

Each run replaces report/results. For HTML, install Java 21 and Node.js and run the full suite first.

```bash
python run.py
npx --yes allure-commandline@2.34.1 generate report/results -o report/html --clean
python -m http.server 8000 --bind 127.0.0.1 --directory report/html
```

Open [Allure](http://127.0.0.1:8000) via HTTP and select Suites → test_api → Create and cancel order. Expand a step to inspect its JSON response. Stop the server with Ctrl+C.

![Allure overview](docs/overview.png)

## Development

[run.py](run.py) forwards Pytest options and exit codes. [test_api.py](test_api.py) collects YAML and runs requests with a five-second timeout, redirects disabled and environment proxies ignored. Add routes in [shop.py](shop.py) and cover success and failure paths in YAML.

[CI](.github/workflows/tests.yml) runs the suite on pushes, pull requests and manual dispatches. It does not publish report attachments. Keep all data fictional because reports contain full responses. This demo supports only the local shop and has no external database, Redis or notification integrations.
