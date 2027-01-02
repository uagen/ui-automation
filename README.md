# Cross-E2E-Test-Framework

[![E2E Tests & Allure Report](https://github.com/uagen/ui-automation/actions/workflows/e2e-allure.yml/badge.svg)](https://github.com/uagen/ui-automation/actions/workflows/e2e-allure.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-E2E-2EAD33?logo=playwright&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-Runner-0A9EDC?logo=pytest&logoColor=white)
![Allure](https://img.shields.io/badge/Allure-Report-FF6B00)

基于 **Python + Pytest + Playwright / Appium** 构建的跨端 E2E 自动化测试框架。Web 端默认接入公开电商靶场 [SauceDemo](https://www.saucedemo.com/) 实现完整的 **POM 分层 + Faker 动态造数 + YAML 数据驱动 + Allure 报告 + GitHub Actions CI/CD 自动部署** 闭环；App 端驱动已完成 **Appium 2.x/3.x + Client 5.x W3C Options** 适配并作为扩展层预留。

- **在线 Allure 报告**：<https://uagen.github.io/ui-automation/>（首次启用需在仓库 `Settings → Pages → Source` 选择 `GitHub Actions`）

---

## 框架架构图

```mermaid
flowchart TB
    subgraph Entry["1. 入口与调度层"]
        Main["main.py (CLI 调度 / 报告生成)"]
        Check["check_config.py (配置校验)"]
        Conf["conftest.py (浏览器复用 / 用例隔离 Context / 失败截图 & Trace)"]
    end

    subgraph Config["2. YAML 分层配置层 (config/)"]
        EnvMgr["env_manager.py (TEST_ENV > browser.yaml > dev)"]
        AccMgr["account_manager.py (secrets.yaml 与环境变量回退)"]
        SetMgr["settings_manager.py (HEADLESS / SLOW_MO 覆盖)"]
        AppCfg["app_config.py (Appium W3C Options)"]
    end

    subgraph Data["3. 测试数据层 (data/)"]
        Loader["data_loader.py (YAML 默认 / PostgreSQL JSONB 切换)"]
        FakerFactory["factories.py (Faker 动态造数工厂)"]
        YamlData["web/saucedemo_cases.yaml"]
        PgSeed["scripts/seed_test_data.py → PostgreSQL"]
    end

    subgraph Driver["4. 驱动层 (driver/)"]
        WebDrv["web_driver.py (Playwright 驱动)"]
        AppDrv["app_driver.py (Appium 驱动，按需懒加载)"]
    end

    subgraph POM["5. 页面对象层 (pages/)"]
        BasePage["web/base_page.py (通用基类)"]
        SaucePages["web/saucedemo/ (Login / Inventory / Cart / Checkout)"]
        AppPages["app/ (预留扩展)"]
    end

    subgraph Tests["6. 测试用例层 (test_cases/)"]
        Auth["test_auth.py (认证与会话)"]
        Cart["test_inventory_cart.py (排序与购物车)"]
        Checkout["test_checkout.py (校验 / 金额计算 / 下单闭环)"]
    end

    subgraph CI["7. 报告与 CI/CD 层"]
        Allure["Allure HTML Report + Trend History"]
        Html["pytest-html 自包含报告"]
        Pages["GitHub Actions → GitHub Pages 自动发布"]
    end

    Main --> Conf
    Check --> EnvMgr
    Check --> AccMgr
    Check --> SetMgr
    Conf --> WebDrv
    Conf --> AppDrv
    Conf --> FakerFactory
    YamlData --> Loader
    YamlData --> PgSeed
    PgSeed -. DATA_SOURCE=db .-> Loader
    Tests --> Loader
    Tests --> SaucePages
    SaucePages --> BasePage
    BasePage --> WebDrv
    AppPages --> AppDrv
    Main --> Allure
    Main --> Html
    Conf --> Allure
    Allure --> Pages
```

---

## 核心工程

1. **会话级浏览器复用 + 用例级上下文隔离**：`web_driver` 仅启动一次 Browser 进程，每条用例通过 `web_page` 创建独立的 `BrowserContext`，避免 Cookie、登录态与购物车相互污染。
2. **失败可观测排障**：用例失败时自动保存 **全屏截图** 与 **Playwright Trace (`.zip`)**，并自动挂载至 Allure 报告附件。
3. **静动结合 + 双数据源切换**：静态边界用例、计税规则、排序矩阵与组合下单场景收敛至 `data/web/saucedemo_cases.yaml`，结账表单与无效凭证由 `Faker`（`data/factories.py`）动态生成；支持 **`DATA_SOURCE=yaml`（默认，零依赖）** 与 **`DATA_SOURCE=db`（PostgreSQL `JSONB`）** 无缝切换，CI 通过 `services: postgres:16-alpine` 完成 Seed → DB 驱动全链路验证。
4. **精确金额断言**：商品价格与订单总额采用 `Decimal` 解析与计算，杜绝浮点精度误差。
5. **配置与密钥解耦**：环境加载按 `TEST_ENV > browser.yaml > dev` 生效；私有站点凭证支持 `${SECRETS.XXX}` 占位符注入，从本地 `secrets.yaml` 或同名环境变量读取（已纳入 `.gitignore`）。
6. **跨端平滑扩展**：Web 与 App 驱动完全解耦，`app_driver` 按需懒加载，已适配 `Appium-Python-Client 3.x~5.x` 与 `Selenium 4.x` 的 W3C `Options` API。
7. **开箱即用 CI/CD**：GitHub Actions 自动运行 Playwright Chromium 测试套件、保留 Allure 趋势历史、归档测试产物并将报告发布到 GitHub Pages。

---

## 目录结构

```text
ui-automation-main/
├── .github/workflows/
│   └── e2e-allure.yml                # GitHub Actions CI + 自动发布 Allure 到 Pages
├── config/                           # YAML 分层配置层
│   ├── accounts/accounts.yaml        #   账号配置（公开靶场演示账号 + 私有密钥占位示例）
│   ├── environments/
│   │   ├── dev.yaml                  #   默认环境（SauceDemo）
│   │   └── prod.yaml                 #   生产占位环境
│   ├── settings/
│   │   ├── browser.yaml              #   浏览器、无头/无痕、移动端模拟配置
│   │   └── report.yaml               #   报告、截图与日志配置
│   ├── account_manager.py
│   ├── app_config.py                 #   Appium W3C Options 配置
│   ├── env_manager.py
│   └── settings_manager.py
├── data/                             # 测试数据层
│   ├── data_loader.py                #   YAML 静态数据加载器
│   ├── factories.py                  #   Faker 动态数据工厂
│   └── web/saucedemo_cases.yaml      #   SauceDemo 参数化测试数据
├── driver/
│   ├── web_driver.py                 #   Playwright Web 驱动（支持 PROXY_SERVER 代理）
│   └── app_driver.py                 #   Appium App 驱动
├── pages/
│   ├── web/
│   │   ├── base_page.py              #   Web 页面基类
│   │   └── saucedemo/                #   Login / Inventory / Cart / Checkout 页面对象
│   └── app/                          #   App 页面对象目录（扩展预留）
├── test_cases/
│   ├── web_test/saucedemo/           #   10 个测试方法 / 19 条业务数据驱动用例
│   └── app_test/                     #   App 测试用例目录（扩展预留）
├── utils/
│   └── screenshot_helper.py          #   通用截图工具（毫秒时间戳防覆盖）
├── conftest.py                       #   Pytest 全局 fixture、markers、失败截图 & Trace
├── main.py                           #   命令行测试入口
├── check_config.py                   #   YAML 配置自检脚本
└── requirements.txt                  #   Python 依赖
```

---

## SauceDemo 用例覆盖清单

共 **10 个测试方法 / 19 条执行用例**（支持 `-m smoke` / `-m negative` / `-m e2e` 分级执行）：

| 模块 | 测试文件 | 覆盖场景 |
| :--- | :--- | :--- |
| 认证与会话 | `test_auth.py` | 正常登录、锁定账号拦截、参数化负向登录（空账号/空密码/错误密码）、Faker 随机无效凭证、退出登录与受保护页拦截 |
| 商品与购物车 | `test_inventory_cart.py` | YAML 驱动 4 种排序业务规则（`az`/`za`/`lohi`/`hilo`）、加购/移除同步角标与清单、继续购物状态保留 |
| 结账与下单 | `test_checkout.py` | 结账必填项参数化校验（姓/名/邮编）、YAML 驱动 3 组商品组合下单闭环（单件/双件/三件 + Faker 填表 + `Decimal` 8% 计税规则精确核对 + 角标清空） |

---

## 快速开始

### 1. 安装依赖

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
```

### 2. 校验配置加载

```bash
python check_config.py
```

### 3. 运行测试

```bash
# 运行全部 Web 用例并生成 pytest-html 报告
python main.py --web

# 运行并生成 Allure 报告（需本机安装 Allure CLI）
python main.py --web --allure

# 无头模式 / 仅跑冒烟用例
HEADLESS=true pytest test_cases/web_test/ -m smoke -v

# 本地需要走代理访问外网时
PROXY_SERVER=http://127.0.0.1:7897 HEADLESS=true python main.py --web --allure

# 可选：切换至 PostgreSQL JSONB 数据库模式（CI 已自动启用 postgres:16-alpine 服务）
docker compose up -d postgres
TEST_DATA_DB_URL=postgresql://qa_user:qa_pass@127.0.0.1:5432/qa_test python scripts/seed_test_data.py --env dev
DATA_SOURCE=db TEST_ENV=dev TEST_DATA_DB_URL=postgresql://qa_user:qa_pass@127.0.0.1:5432/qa_test pytest test_cases/web_test/ -v
```

### 4. 查看本地 Allure 报告

```bash
allure open reports/allure_report
```

---

## 安全说明

- `SauceDemo` 账号与密码为官方公开演示凭证，非真实业务密钥。
- 接入私有项目时，请勿在仓库提交真实密码，统一使用 `${SECRETS.XXX}` 占位符，并通过本地 `config/accounts/secrets.yaml`（已被 `.gitignore` 忽略）或 CI Secrets / 环境变量注入。
