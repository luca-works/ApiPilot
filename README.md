<div align="center">
<img src="docs/logo.svg" width="84" alt="ApiPilot">
<h1>ApiPilot</h1>
<p>用 YAML 描述一次完整的 API 交互，从登录到取消订单。</p>

[![API tests](https://github.com/luca-works/ApiPilot/actions/workflows/tests.yml/badge.svg)](https://github.com/luca-works/ApiPilot/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776ab)
![Allure](https://img.shields.io/badge/Allure-2-168674)

简体中文 · [English](README_EN.md) · [快速开始](#快速开始) · [用例格式](#用例格式) · [查看报告](#查看报告)
</div>

ApiPilot 是一个基于 Pytest、Requests 和 Allure 的接口自动化框架。它把 YAML 用例生成可执行的 Python 测试，支持接口依赖、变量缓存、后置处理、数据库断言和报告通知。安装依赖后，无需申请 API 密钥、准备数据库或单独启动服务。默认演示模式下，每个场景都通过真实 HTTP 请求访问自己的本地 Flask 商城，场景结束后自动释放端口和数据。

## 快速开始

在 macOS 或 Linux 上使用 Python 3.11，先进入一个空的工作目录。

```bash
git clone https://github.com/luca-works/ApiPilot.git
cd ApiPilot
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

完整运行应显示 **25 passed**。第一次阅读建议从 [订单场景](data/store.yaml) 的 `Create and cancel order` 开始。

```bash
python run.py -k "create and cancel" -v
python run.py -k "quantity or page"
python run.py -x --tb=short
```

## 演示覆盖

| 场景 | 数量 | 验证内容 |
| --- | ---: | --- |
| 登录和访问控制 | 7 | 登录后读取资料、错误凭据、无效会话 |
| 商品 | 9 | 搜索、分页、无效页码、提取商品 ID、详情 |
| 购物车 | 5 | 数量类型和边界、修改与删除 |
| 订单 | 4 | 空购物车、订单不存在、下单与取消、结算清空购物车 |

![Allure 中的六步订单场景](docs/order.png)

## 执行流程

```mermaid
flowchart LR
    A["data/*.yaml"] --> B["TestCaseAutomaticGeneration 生成测试"]
    B --> C["CaseData 解析与参数化"]
    C --> D["注册用例池并解析变量"]
    D --> E["RequestControl 执行依赖与请求"]
    E --> F["响应缓存与 TearDownHandler"]
    F --> G["Assert 校验状态码、JSONPath 或 SQL"]
    G --> H["Allure 结果与可选通知"]
```

| 路径 | 职责 |
| --- | --- |
| [run.py](run.py) | 生成测试、调用 Pytest、传递退出码、按配置生成报告和通知 |
| [common](common) · [Enums](Enums) | 配置、路径、请求类型和断言枚举 |
| [data/store.yaml](data/store.yaml) | 25 条可独立执行的商城用例 |
| [test_case/conftest.py](test_case/conftest.py) | 注册用例池、检查重复 ID、隔离演示数据、处理跳过 |
| [utils/readFilesUtils](utils/readFilesUtils) | 模板生成、字段校验、动态变量 |
| [utils/requestsUtils](utils/requestsUtils) | 请求、前置依赖、响应提取、后置处理 |
| [utils/assertUtils](utils/assertUtils) | 断言分派与比较方法 |
| [utils/cacheUtils](utils/cacheUtils) · [utils/mysqlUtils](utils/mysqlUtils) | 文件缓存、Redis 工具、MySQL 查询 |
| [utils/noticUtils](utils/noticUtils) | 钉钉、企业微信、邮件和飞书通知 |
| [shop.py](shop.py) | 演示商城，使用独立内存数据和动态端口 |

## 用例格式

在 `data/` 下新建 `catalog.yaml`，使用 UTF-8 和合法的 Python 模块名。保存以下内容后执行 `python run.py -k notebook`。新增示例会使全量数量变为 26 条。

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

每个文件包含一个 `case_common` 和至少一个全局唯一的用例 ID。生成代码位于 `test_case/`，默认每次运行重新生成。请直接编辑 YAML。删除或重命名 YAML 时，也要移除对应的本地生成文件。

| 字段 | 用法 |
| --- | --- |
| detail / is_run | 用例名称和执行开关，false 表示跳过 |
| host / url | 主机变量与接口路径拼接，演示模式会替换 `${{host}}` |
| method / requestType | HTTP 方法和传参方式，支持 JSON、PARAMS、NONE、FILE、EXPORT 和原有的 DATE |
| headers / data | 请求头与请求数据，无数据时分别使用 {} 和 null |
| dependence_case / dependence_case_data | 是否执行依赖及依赖规则 |
| sql / setup_sql / teardown_sql | 断言查询、前置 SQL 和清理 SQL，演示中关闭 |
| assert | status_code 为 HTTP 状态码，其余每项包含 jsonpath、type、value、AssertType |
| response_cache / current_request_set_cache | 分别用于单项和多项提取 |
| before / teardown | 复用前置步骤或指定后置请求 |

### 两种接口关联方式

**跨用例依赖** · 在 [store_15](data/store.yaml) 中，框架从用例池取出 store_08，执行列表查询并提取首个商品 ID。单独运行 `python run.py -k "Find and product"` 也能完成关联。

```yaml
url: /products/$url_param{item}
dependence_case: true
dependence_case_data:
  - case_id: store_08
    dependent_data:
      - dependent_type: response
        jsonpath: $.items[0].id
        replace_key: "$url_param{item}"
```

**步骤和缓存** · store_24 通过 before 顺序引用 case_common.fixtures 中的登录、加购、下单、查询和取消步骤。登录步骤把 `$.token` 写入 session，后续请求用 `Bearer $cache{session}` 读取。每个步骤都执行断言，最终再次查询并验证订单已取消。

```yaml
response_cache:
  cache_name: session
  cache_type: response
  jsonpath: $.token
```

### 断言与扩展

默认 `AssertType: null` 比较 JSONPath 的首个匹配值，路径缺失时失败。数据库比对使用 `AssertType: SQL`，value 填 SQL 结果的 JSONPath。数据库开关关闭时 SQL 比对会跳过，不能据此判断数据库验证成功。

| 类型 | 可用操作 |
| --- | --- |
| 相等和大小 | `==`、not_eq、str_eq、lt、le、gt、ge |
| 长度 | len_eq、len_lt、len_le、len_gt、len_ge |
| 包含和前后缀 | contains、contained_by、startswith、endswith |

动态变量在 [Context](utils/readFilesUtils/regularControl.py) 中定义，例如 `${{get_time}}`。新增断言需同步更新 [枚举](Enums/assertMethod_enum.py)、[比较函数](utils/assertUtils/assert_type.py) 和 [分派逻辑](utils/assertUtils/assertControl.py)。

## 环境与可选集成

如需本地覆盖，执行 `cp common/config.yaml common/config.local.yaml`。该文件完整替代默认配置，已被 Git 忽略。默认用例面向演示商城。切换外部环境前请先隔离演示用例，避免把下单和删除请求发送到真实系统。

| 配置 | 行为 |
| --- | --- |
| Env | demo 启动本地商城。其他值使用配置中的 host，请只连接获授权的测试环境 |
| real_time_update_test_cases | true 每次重建测试文件，false 仅生成缺失文件 |
| MySqlDB | switch 默认 false。启用前配置 host、user、password、db 和最小权限测试账号 |
| Redis | RedisHandler 读取 REDIS_HOST、REDIS_PORT、REDIS_PASSWORD，默认流程使用文件缓存 |
| NotificationType | 0 关闭，1 钉钉，2 企业微信，3 邮件，4 飞书 |
| 通知参数 | 钉钉填 webhook 和 secret，企业微信填 webhook，飞书填 webhook 和 report_url，邮件填 send_user、email_host、stamp_key 和 send_list，使用 SMTP SSL 465 |
| excel_report | true 时生成 Files/自动化异常测试用例.xlsx，记录失败和异常，默认不发送附件 |

启用 Excel 或通知时需要 PATH 中有 `allure` 命令。请自行配置可访问的报告地址。默认演示和 CI 不连接数据库、不发消息。外部服务需要单独联调。

## 查看报告

每次运行都会清空并重建 `report/results/`。查看完整报告前请先执行全量测试。可选安装 Java 21 和 Node.js，使用以下命令生成并打开报告。

```bash
python run.py
npx --yes allure-commandline@2.34.1 generate report/results -o report/html --clean
python -m http.server 8000 --bind 127.0.0.1 --directory report/html
```

访问 [本地报告](http://127.0.0.1:8000)，进入 Suites → test_case → test_store → TestStore → Create and cancel order，展开各步骤查看响应附件。按 Ctrl+C 关闭报告服务。

![25 条用例的本地执行结果](docs/overview.png)

## CI 与排错

[GitHub Actions](.github/workflows/tests.yml) 在推送、拉取请求和手动触发时安装依赖并运行全量测试。断言失败会使任务失败。工作流不上传响应附件。

- **找不到模块** — 确认已激活虚拟环境，用同一个 Python 执行安装和测试。
- **变量不存在** — 检查前一步的 cache_name和执行顺序，场景之间不共享变量。
- **JSONPath 匹配数异常** — 查看响应结构，检查路径和数组下标。
- **报告页面空白** — 通过本地 HTTP 服务打开，避免直接双击 HTML 文件。

## 发布与数据边界

仅运行可信 YAML。框架会生成 Python 文件，并支持配置 SQL 及后置请求。请求默认超时 10 秒。演示数据均为虚构值。日志、缓存和报告可能含完整请求、响应及本机路径，分享前请检查并脱敏。请勿提交本地配置、生成代码和运行产物。

维护者 · [luca](https://github.com/luca-works)
