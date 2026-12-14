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

Save this as `data/catalog.yaml` and run `python run.py -k notebook`.

```yaml
case_common:
  allureEpic: ApiPilot
  allureFeature: Catalog
  allureStory: Lookup
catalog_01:
  detail: Read notebook
  host: ${{host}}
  url: /products/1
  method: GET
  requestType: NONE
  headers: {}
  data: null
  is_run: true
  dependence_case: false
  sql: null
  assert:
    status_code: 200
    product:
      jsonpath: $.name
      type: ==
      value: Notebook
      AssertType: null
```

Each file has a case_common block and globally unique case IDs. Edit YAML directly. The runner generates Python modules under test_case before Pytest collection. Remove the corresponding generated module when deleting a YAML file.

The host variable is resolved by Context. Use JSON for JSON bodies, PARAMS for query parameters and NONE for requests without a body. Each assertion specifies a JSONPath, comparison type, expected value and AssertType. A missing path fails the check. See [comparison operators](Enums/assertMethod_enum.py).

### Dependencies and state

In [the suite](data/store.yaml), store_15 calls store_08 through dependence_case_data, extracts the first product ID and replaces the URL parameter. Run it independently with `python run.py -k "Find and product"`. For a multi-step workflow, store_24 references case_common.fixtures through before. Each request runs its own assertions. The response_cache field captures the login token for later use as `$cache{session}`.

## Reports

Each run replaces report/results. For HTML, install Java 21 and Node.js and run the full suite first.

```bash
python run.py
npx --yes allure-commandline@2.34.1 generate report/results -o report/html --clean
python -m http.server 8000 --bind 127.0.0.1 --directory report/html
```

Open [Allure](http://127.0.0.1:8000) via HTTP and select Suites → test_case → test_store → TestStore → Create and cancel order. Expand a step to inspect its JSON response. Stop the server with Ctrl+C.

![Allure overview](docs/overview.png)

## Configuration and development

[run.py](run.py) generates tests and propagates Pytest exit codes. [Fixtures](test_case/conftest.py) register cases and isolate the demo store. [RequestControl](utils/requestsUtils/requestControl.py) resolves dependencies and sends requests with a default timeout of ten seconds. [TearDownHandler](utils/requestsUtils/teardownControl.py) processes follow-up requests before [Assert](utils/assertUtils/assertControl.py) checks results.

Copy common/config.yaml to common/config.local.yaml for a complete local override. Env defaults to demo. Isolate demo cases before switching to any authorized external test system. The sample suite creates and cancels orders.

- MySqlDB.switch enables database queries and SQL checks. Disabled SQL checks are skipped.
- RedisHandler reads REDIS_HOST, REDIS_PORT and REDIS_PASSWORD. The demo uses a file cache.
- NotificationType selects off (0), DingTalk (1), WeCom (2), email (3) or Feishu (4). Populate the matching local settings first.
- excel_report exports failures to Files/. Notifications and Excel export require the allure executable on PATH.

[CI](.github/workflows/tests.yml) runs the demo on pushes, pull requests and manual dispatches. Only use trusted YAML. Generated Python, logs, caches and attachments may contain request data, responses and machine paths. Keep them private. External integrations require separate testing.
