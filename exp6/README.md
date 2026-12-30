# 实验 6（期末作业）：Flaskr 软件依赖审查与修复验收（2026-11-22）

按实验六手册方式二完成：解析 Flaskr 升级前后两组依赖快照 → 逐项核对两条官方漏洞公告 → 实际调用大模型审查 → 用公告与 JSON 报告核验模型结论 → 给出修复优先级与验收建议（未开发博客系统）。

## 实验内容

1. **项目与依赖**：抓取 [Flaskr 官方 pyproject.toml](https://github.com/pallets/flask/blob/main/examples/tutorial/pyproject.toml)，`dependencies` 仅声明 `"flask"`；由 before.json 中 Flask 2.2.4 的 `metadata.requires_dist`（`Werkzeug (>=2.2.2)` 等）证实依赖链 **Flaskr → Flask → Werkzeug**（Werkzeug 为间接依赖）。
2. **两份解析报告**：在空目录中用 Python 3.12.10 建 venv（pip 升至 26.3），按手册执行两条 `pip install --dry-run --ignore-installed --only-binary=:all: --report` 命令，生成 pip 官方安装报告格式的 `before.json`（6 包）与 `after.json`（7 包，Flask 3.x 新增 blinker）。
3. **官方公告**：抓取公告 A（CVE-2023-30861 / GHSA-m2qf-hxjv-5gpq，flask，CVSS 7.5）与公告 B（CVE-2024-34069 / GHSA-2g68-c3qc-8985，werkzeug，CVSS 7.5），并与公告仓库页交叉核对。
4. **人工排查**：升级前两项均命中、升级后均未命中；列出 7 项待核实的生产部署配置（公告 A 的 5 个触发条件 + 调试器开关 + 依赖锁定方式）。
5. **大模型审查**：调用 DeepSeek `deepseek-flash`（输入 486 / 输出 1106 token，按讲义高峰价估算约 0.0098 元），完整输入与首次输出原文保留在 `exp6_results/llm_input.txt`、`llm_output.txt`。
6. **核验**：用公告区间与 JSON 报告逐条核验，统计正确数并解释核验过程。

## 关键结果（摘自 `exp6_results/`）

| 公告 | 受影响区间 | 修复版本 | 升级前 | 升级后 | 模型判断（升级前/后） |
|------|-----------|----------|--------|--------|----------------------|
| CVE-2023-30861 | < 2.2.5；>= 2.3.0, < 2.3.2 | 2.2.5 / 2.3.2 | Flask 2.2.4 命中 | Flask 3.0.3 未命中 | 命中 / 未命中（正确） |
| CVE-2024-34069 | < 3.0.3 | 3.0.3 | Werkzeug 2.2.3 命中 | Werkzeug 3.0.3 未命中（恰为首修复版） | 命中 / 未命中（正确） |

- **模型版本判断正确数：4 / 4**，其引用的区间与修复版本均与原始公告一致。
- 解析结果：before = Flask 2.2.4 / Werkzeug 2.2.3 / click 8.5.1 / itsdangerous 2.2.0 / Jinja2 3.1.6 / MarkupSafe 3.0.4；after 在此基础上 Flask 3.0.3 / Werkzeug 3.0.3 / blinker 1.9.0。
- **修复优先级**：Werkzeug ≥ 3.0.3（受影响区间覆盖全部 <3.0.3，调试器 RCE 可达性最直接）先于 Flask ≥ 2.3.2（会话 cookie 泄露需 5 个部署条件同时成立）；实测的 Flask 3.0.3 + Werkzeug 3.0.3 组合一次覆盖两条公告，建议整体升级而非中间版本。
- **发现一处公告数据差异**：公告仓库页"受影响版本"一栏对 A 粗显示 `<2.3.1`，而 GitHub 全局漏洞库精确区间为 `<2.2.5` 与 `>=2.3.0, <2.3.2`，两边修复版本一致（2.2.5 / 2.3.2）；对四项判断结论无影响，报告中已作交叉核对记录。

## 运行

密钥只从环境变量读取，代码与输出均不含密钥；不设置密钥时自动跳过大模型步骤（其余步骤照常）：

```powershell
# 在仓库根目录安装依赖（仅首次）
python -m pip install -r requirements.txt

# 进入 exp6 目录执行（脚本自动建 .venv、生成 before/after.json、抓公告、调模型、核验）
cd exp6
$env:DEEPSEEK_API_KEY = "你的密钥"   # 可选
python exp6.py
```

当前脚本用启动它的 Python 解释器创建项目内 `.venv`，Windows/Linux 路径均支持；要复现原始报告中的 pip 解析结果，建议使用 Python 3.12。若平台更改模型名，可设置 `DEEPSEEK_MODEL` 覆盖默认的 `deepseek-flash`。完整大模型步骤还需要安装根目录 `requirements.txt` 中的 `openai`；不设密钥时会自动跳过该步骤。

## 说明

- 手册建议 Python 3.11，本机未安装；实际用 `py -3.12`（Python 3.12.10），目标包与多数依赖均为 `py3-none-any` 纯 Python wheel，解析结果不受影响。
- `before.json`、`after.json`、公告 JSON 与 `pyproject_flaskr.toml` 是原始运行时的快照。重跑脚本会重新联网抓取 Flaskr 的 `main` 分支、最新公告并让 pip 重新解析依赖，因此次要依赖版本、公告元数据、token 数与模型输出都可能变化；原始报告中的数值应结合这些快照核对，不同日期重跑时不应期待与快照逐字相同。
- 手册链接的 pip 报告格式：https://pip.pypa.io/en/stable/reference/installation-report/
- `第6次实验报告.docx` 为提交给课程的报告，不入库；本目录保留代码与全部运行证据（日志、两份 JSON、公告 JSON、人工排查/核验 JSON、大模型输入输出原文、截图与版本对照图）。
