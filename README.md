<div align="center">
<img src="docs/logo.svg" width="84" alt="ApiPilot">
<h1>ApiPilot</h1>
<p>用 YAML 描述一次完整的 API 交互，从登录到取消订单。</p>

[![API tests](https://github.com/luca-works/ApiPilot/actions/workflows/tests.yml/badge.svg)](https://github.com/luca-works/ApiPilot/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776ab)
![Allure](https://img.shields.io/badge/Allure-2-168674)

简体中文 · [English](README_EN.md) · [快速开始](#快速开始) · [用例格式](#用例格式) · [查看报告](#查看报告)
</div>

ApiPilot 是一个可离线运行测试的 Python 接口自动化示例。安装依赖后，无需申请 API 密钥、准备数据库或单独启动服务。每个场景都通过真实 HTTP 请求访问自己的本地 Flask 商城，场景结束后自动释放端口和数据。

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

完整运行应显示 **25 passed**。第一次阅读建议从 [订单场景](cases/store.yaml) 的 `Create and cancel order` 开始。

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
    A["cases/*.yaml"] --> B["Pytest 参数化"]
    B --> C["独立本地商城"]
    C --> D["Requests 发送请求"]
    D --> E["状态码和 JSONPath 断言"]
    E -->|保存变量供下一步使用| D
    E --> F["Allure 结果"]
```

[run.py](run.py) 传递 Pytest 参数和退出码。[test_api.py](test_api.py) 负责收集场景、变量替换和断言。[shop.py](shop.py) 定义商城路由及内存状态。每条场景独立运行，步骤按顺序执行，失败后停止该场景。

## 用例格式

在 `cases/` 下新增一个 UTF-8 编码的 `.yaml` 文件，顶层为场景列表。以下示例可以直接保存为 `cases/profile.yaml`，再执行 `python run.py -k MyProfile`。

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

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| name | 是 | 全局唯一的场景名，可用于 -k 筛选 |
| steps | 是 | 非空步骤列表 |
| method / path | 是 | HTTP 方法和以 / 开头的相对路径，可含查询参数 |
| status | 是 | 期望的 HTTP 状态码，使用整数 |
| json | 否 | JSON 请求体，保留字符串前导零时请加引号 |
| token | 否 | 自动加上 Bearer 前缀 |
| expect | 否 | JSONPath 到预期值的映射，比较类型和值 |
| save | 否 | 变量名到 JSONPath 的映射，只在当前场景内有效 |

提取表达式必须恰好命中一个值。用 `$.items[0].id` 取首个商品编号，或用 `$.items` 比较整个数组。占位符如 `/orders/{order}` 以字符串形式替换。所有响应均应为 JSON。

## 查看报告

每次运行都会清空并重建 `report/results/`。查看完整报告前请先执行全量测试。可选安装 Java 21 和 Node.js，使用以下命令生成并打开报告。

```bash
python run.py
npx --yes allure-commandline@2.34.1 generate report/results -o report/html --clean
python -m http.server 8000 --bind 127.0.0.1 --directory report/html
```

访问 [本地报告](http://127.0.0.1:8000)，进入 Suites → test_api → Create and cancel order，展开各步骤查看响应附件。按 Ctrl+C 关闭报告服务。

![25 条用例的本地执行结果](docs/overview.png)

## CI 与排错

[GitHub Actions](.github/workflows/tests.yml) 在推送、拉取请求和手动触发时安装依赖并运行全量测试。断言失败会使任务失败。工作流不上传响应附件。

- **找不到模块** — 确认已激活虚拟环境，用同一个 Python 执行安装和测试。
- **变量不存在** — 检查前一步的 save 名称和执行顺序，场景之间不共享变量。
- **JSONPath 匹配数异常** — 查看响应结构，检查路径和数组下标。
- **报告页面空白** — 通过本地 HTTP 服务打开，避免直接双击 HTML 文件。

## 扩展和数据边界

新增接口时在 `shop.py` 的 `create_app()` 内注册路由，再补充正常和异常用例。提交前运行 `python run.py` 并同步更新文档中的场景数。

演示固定使用回环地址和动态端口，关闭环境代理和自动重定向，请求超时设为 5 秒。登录值均为虚构常量。报告附件包含完整演示响应，请勿填入真实凭据或客户数据。当前版本仅支持本地商城，未接入外部数据库、Redis 或消息通知。

维护者 · [luca](https://github.com/luca-works)
