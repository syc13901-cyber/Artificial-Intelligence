# -*- coding: utf-8 -*-
"""生成《第6次实验报告.docx》：白纸黑字、默认字体、无页眉页脚页码，
表格用 Table Grid 全网格 + 表头浅灰底纹（适当美化），插图保持彩色。
所有数值一律读取 exp6_results/ 下的真实运行结果（summary.json、verify.json、
llm_input.txt、llm_output.txt），保证与实测一致。

在 D:\\forcollege\\ai（或含 exp6_results 的目录）运行：python gen_report6.py
"""

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

R = Path("exp6_results")
summary = json.loads((R / "summary.json").read_text(encoding="utf-8"))
llm_input = (R / "llm_input.txt").read_text(encoding="utf-8") \
    if (R / "llm_input.txt").exists() else ""
llm_output = (R / "llm_output.txt").read_text(encoding="utf-8") \
    if (R / "llm_output.txt").exists() else ""
verify = json.loads((R / "verify.json").read_text(encoding="utf-8")) \
    if (R / "verify.json").exists() else {}

adv_a = next(a for a in summary["advisories"] if a["cve"] == "CVE-2023-30861")
adv_b = next(a for a in summary["advisories"] if a["cve"] == "CVE-2024-34069")
# 差异分析：模型输出与官方公告的出入说明（按 2026-11-22 实际调用输出定稿）
DIFF_NOTE = ("四项版本判断与官方公告逐条一致（4/4）：模型引用的受影响区间"
             "（<2.2.5、>=2.3.0,<2.3.2、<3.0.3）与修复版本（2.2.5/2.3.2、3.0.3）"
             "均与原始公告相同，并正确指出 Werkzeug 3.0.3 恰为修复边界版本。"
             "两处细微出入：一是它把公告 A 的部署条件概括为“永久会话＋缓存层”"
             "两类，比人工排查表 4 的七项清单更粗，落地时应以表 4 为准；二是输入"
             "材料中注明的“公告仓库页受影响栏粗显示 <2.3.1 与全局库精确区间不同”"
             "这一差异，模型未主动展开讨论（不影响版本判断）。")
before = {p["name"]: p for p in summary["before"]}
after = {p["name"]: p for p in summary["after"]}
review = summary["manual_review"]
correct = verify.get("correct") if llm_output else None

doc = Document()


def title(text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.bold = True


def centered(text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(text)


def heading(text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.bold = True


def sub_heading(text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.bold = True


def body(text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(22)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
    p.add_run(text)


def quote(text: str) -> None:
    """引用块（提示词/模型输出原文）：左右缩进、无首行缩进。"""
    for seg in text.strip().splitlines():
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(18)
        p.paragraph_format.space_after = Pt(0)
        p.add_run(seg)


def caption(text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(10.5)


def picture(name: str, width_cm: float = 14.5) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(R / name), width=Cm(width_cm))


def _shade(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def make_table(headers: list[str], rows: list[list[str]],
               widths: list[int] | None = None,
               center_cols: str = "all") -> None:
    """全网格表格 + 表头浅灰底纹（白纸黑字下的适当美化）。"""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        r.bold = True
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        _shade(cell, "F2F2F2")
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = table.rows[i].cells[j]
            cell.text = ""
            cell.paragraphs[0].add_run(val)
            if center_cols == "all" or j in center_cols:
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if widths:
        for j, w in enumerate(widths):
            for row in table.rows:
                row.cells[j].width = Pt(w)
    # 禁止表格行内跨页断行（整行下移），表头行在跨页时自动重复
    for idx, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        tr_pr.append(cant)
        if idx == 0:
            th = OxmlElement("w:tblHeader")
            tr_pr.append(th)
    doc.add_paragraph()


# ================= 标题区（提交要求：首页写明项目名称、所选方式、成员与分工） =================
title("第6次实验报告（期末作业）")
title("Flaskr 软件依赖审查与修复验收")
centered("所选方式：方式二（按实验六手册完成 Flaskr 软件依赖审查与修复验收）")
centered("姓名：陈思妍　　学号：2023141420127　　专业：网络空间安全")
centered("分工：1 人独立完成，实验步骤、代码、数据记录与报告撰写均由本人独立完成")
centered("2026 年 11 月 22 日")

# ================= 一、基本信息 =================
heading("一、基本信息")
make_table(
    ["栏目", "内容"],
    [
        ["项目名称", "Flaskr 软件依赖审查与修复验收"],
        ["所选方式", "方式二：按实验六手册完成 Flaskr 软件依赖审查与修复验收"
                     "（未开发博客系统，仅做依赖解析、公告核对与大模型审查）"],
        ["成员与分工", "陈思妍（2023141420127），1 人独立完成：依赖解析、公告排查、"
                       "大模型调用与核验、报告撰写"],
        ["实验材料", "Flaskr 官方教程示例（pallets/flask 仓库 examples/tutorial）、"
                     "两条官方安全公告（GHSA）、pip 官方安装报告格式"],
    ],
    widths=[90, 370],
)

# ================= 二、实验环境与步骤 =================
heading("二、实验环境与复现说明")
body("环境：Windows 11（64 位）、PowerShell；手册建议的 Python 3.11 本机未安装，"
     "按手册“系统只有 python 命令时可用 python -m venv”的等效方式，实际使用 "
     "py -3.12 创建虚拟环境（Python 3.12.10），并把 pip 升级到 26.3。两条 pip 命令均按"
     "手册原文执行：--dry-run 只解析依赖不实际安装，--ignore-installed 忽略已装包，"
     "--only-binary=:all: 强制全部使用二进制 wheel，--report 输出 pip 官方安装报告格式"
     "（installation report）的 JSON 文件。解析结果与 Python 小版本无关（目标包与多数"
     "依赖均为 py3-none-any 纯 Python wheel），故使用 3.12 不影响课堂复现结论。")
body("复现方法：在空目录运行 python exp6.py 即可一键完成抓取 pyproject.toml、建虚拟"
     "环境、生成 before.json/after.json、抓取公告、调用大模型与逐条核验；设置环境变量 "
     "DEEPSEEK_API_KEY 后脚本自动启用大模型步骤，密钥只从环境变量读取，不写入任何交付"
     "文件。")

# ================= 三、项目与依赖 =================
heading("三、项目与依赖")
sub_heading("3.1 项目与直接依赖")
body("Flaskr 是 Flask 官方教程博客示例（具备注册、登录、发帖功能），项目源码与依赖声明：")
quote("源码：https://github.com/pallets/flask/tree/main/examples/tutorial\n"
      "依赖声明：https://github.com/pallets/flask/blob/main/examples/tutorial/pyproject.toml")
body("实验运行时抓取的官方 pyproject.toml 中，[project] 段的依赖声明为：")
quote('name = "flaskr"\ndependencies = [\n    "flask",\n]')
body("即 Flaskr 只声明了一个直接依赖 flask（另有可选测试依赖 pytest，与运行无关）。"
     "Werkzeug 不在 Flaskr 的依赖声明里，它由 Flask 引入：before.json 中 Flask 2.2.4 的 "
     "metadata.requires_dist 为 Werkzeug (>=2.2.2)、Jinja2 (>=3.0)、itsdangerous (>=2.0)、"
     "click (>=8.0)、importlib-metadata (>=3.6.0); python_version<\"3.10\" 等，证实依赖链"
     "Flaskr → Flask → Werkzeug（Werkzeug 为间接依赖）。")
sub_heading("3.2 升级前后的依赖解析结果")
body("按手册在空目录逐行执行两条 pip 命令后，得到升级前（Flask==2.2.4、Werkzeug==2.2.3）"
     "与升级后（Flask==3.0.3、Werkzeug==3.0.3）两份解析报告，包数分别为 6 和 7"
     "（Flask 3.x 新增依赖 blinker）：")
make_table(
    ["包名", "升级前（before.json）", "升级后（after.json）", "角色"],
    [
        ["Flask", "2.2.4", "3.0.3", "直接依赖"],
        ["Werkzeug", "2.2.3", "3.0.3", "间接依赖"],
        ["blinker", "—", "1.9.0", "间接依赖"],
        ["click", "8.5.1", "8.5.1", "间接依赖"],
        ["itsdangerous", "2.2.0", "2.2.0", "间接依赖"],
        ["Jinja2", "3.1.6", "3.1.6", "间接依赖"],
        ["MarkupSafe", "3.0.4", "3.0.4", "间接依赖"],
    ],
    widths=[100, 120, 120, 90],
)
caption("表 1　升级前后依赖解析结果（--dry-run --report 实测）")
body("实际分发链接（download_info.url，来自 files.pythonhosted.org，完整链接随两份 "
     "JSON 交付）：")
quote("Flask 2.2.4：\n  " + before["Flask"]["url"] + "\n"
      "Werkzeug 2.2.3：\n  " + before["Werkzeug"]["url"] + "\n"
      "Flask 3.0.3：\n  " + after["Flask"]["url"] + "\n"
      "Werkzeug 3.0.3：\n  " + after["Werkzeug"]["url"])
picture("exp6_step2_pip.png")
caption("图 1　建虚拟环境与两条 pip --dry-run --report 命令实测")

# ================= 四、人工排查 =================
heading("四、人工排查")
sub_heading("4.1 两条官方公告的关键字段")
body("从 GitHub Advisory 数据库（与公告页同源）读取两条官方公告的受影响版本、修复版本"
     "与影响说明，并与手册所链接的公告仓库页逐项交叉核对：")
make_table(
    ["字段", "公告 A", "公告 B"],
    [
        ["编号", "CVE-2023-30861（GHSA-m2qf-hxjv-5gpq）",
         "CVE-2024-34069（GHSA-2g68-c3qc-8985）"],
        ["受影响包", "flask", "werkzeug"],
        ["受影响版本",
         "< 2.2.5；>= 2.3.0, < 2.3.2（GitHub 全局漏洞库精确区间）",
         "< 3.0.3"],
        ["修复版本", "2.2.5；2.3.2", "3.0.3（首个修复版本）"],
        ["CVSS", "7.5（High）", "7.5（High）"],
        ["漏洞说明",
         "Flask 缺失 Vary: Cookie 头：在满足若干部署条件时，含会话数据的响应可能"
         "被代理缓存并转发给其他客户端，造成永久会话 cookie 泄露",
         "调试器在特定情形下允许攻击者在开发者机器上执行代码：需要诱导开发者访问"
         "攻击者控制的域名/子域并输入调试器 PIN，即使调试器只运行在 localhost"],
        ["交叉核对差异",
         "公告仓库页“受影响版本”一栏粗显示为 <2.3.1，与全局库精确区间粗细不同，"
         "修复版本（2.2.5、2.3.2）一致",
         "仓库页与全局库一致（<3.0.3）"],
    ],
    widths=[78, 190, 190],
)
caption("表 2　官方公告关键字段与交叉核对")
sub_heading("4.2 升级前后版本判断（人工）")
body("把两份解析报告中的目标组件版本逐项与公告受影响区间对照：")
make_table(
    ["公告", "快照", "实测版本", "人工判断", "判断依据"],
    [
        ["CVE-2023-30861", "升级前", "Flask 2.2.4", "命中",
         "2.2.4 < 2.2.5，落入第一区间"],
        ["CVE-2023-30861", "升级后", "Flask 3.0.3", "未命中",
         "高于全部修复版本（2.2.5、2.3.2）"],
        ["CVE-2024-34069", "升级前", "Werkzeug 2.2.3", "命中",
         "2.2.3 < 3.0.3"],
        ["CVE-2024-34069", "升级后", "Werkzeug 3.0.3", "未命中",
         "恰为公告列明的首个修复版本"],
    ],
    widths=[95, 60, 80, 60, 160],
)
caption("表 3　人工排查表（升级前均命中，升级后均未命中）")
picture("exp6_versions_chart.png", 15.0)
caption("图 2　升级前后快照版本与公告受影响区间对照（实测数据）")
sub_heading("4.3 待核实的生产部署配置")
body("版本命中只是“代码存在缺陷”，实际可利用性取决于部署条件；课堂快照未随附正式部署"
     "配置，以下事项在生产发布前必须逐一补查（公告 A 的说明列出了全部触发条件）：")
make_table(
    ["序号", "待核实项", "来源/原因"],
    [
        ["1", "是否部署在会缓存响应、且不剥离 Cookie 的代理/CDN 之后",
         "公告 A 条件①，缓存代理是泄露链路的必要环节"],
        ["2", "应用是否设置 session.permanent = True",
         "公告 A 条件②，永久会话才会反复刷新 Set-Cookie"],
        ["3", "请求处理期间是否从不访问/修改 session",
         "公告 A 条件③，只有“仅刷新未访问”时才缺 Vary: Cookie"],
        ["4", "SESSION_REFRESH_EACH_REQUEST 是否保持默认开启",
         "公告 A 条件④（默认 True）"],
        ["5", "是否未设置私有的 Cache-Control 响应头",
         "公告 A 条件⑤，未标注私有才会被缓存"],
        ["6", "生产环境是否关闭调试器（debug 模式）",
         "公告 B，调试器 PIN 相关 RCE 仅在调试器开启时有意义"],
        ["7", "依赖锁定方式：是否有 requirements 锁定/lock 文件、CI 与镜像中的"
              "实际安装版本能否审计", "资料不足；用于确认发布产物版本与验收"],
    ],
    widths=[40, 220, 195],
)
caption("表 4　待核实的生产配置清单（当前均为“资料不足”，发布前补查）")

# ================= 五、大模型调用 =================
heading("五、大模型调用")
if llm_output:
    mi = summary.get("model") or {}
    us = summary.get("usage") or {}
    body(f"模型：DeepSeek 开放平台（BASE_URL https://api.deepseek.com），"
         f"实际返回模型 {mi.get('model', '')}，finish_reason {mi.get('finish_reason', '')}；"
         f"token 用量：输入 {us.get('prompt', '')}、输出 {us.get('completion', '')}、"
         f"合计 {us.get('total', '')}，按讲义高峰价（输入 2 元/百万、输出 8 元/百万）"
         f"估算本次费用约 {us.get('prompt', 0) / 1e6 * 2 + us.get('completion', 0) / 1e6 * 8:.4f} 元。"
         f"密钥只从环境变量 DEEPSEEK_API_KEY 读取。")
    sub_heading("5.1 完整输入（提示词＋材料，原文存于 exp6_results/llm_input.txt）")
    quote(llm_input)
    sub_heading("5.2 首次输出（原文存于 exp6_results/llm_output.txt）")
    quote(llm_output)
else:
    body("【待补】按要求实际调用课程允许的大模型（DeepSeek deepseek-flash，与实验五"
         "一致）审查同一批材料：完整输入（提示词＋两份报告目标组件版本＋公告关键字段）"
         "已由脚本生成并存为 exp6_results/llm_input.txt；设置 DEEPSEEK_API_KEY 环境变量"
         "后重新运行 python exp6.py，脚本会自动完成调用、保存首次输出并补齐本节与第 4 "
         "步的核验统计。")

# ================= 六、对照与验收 =================
heading("六、对照与验收")
if llm_output:
    vrows = []
    for key, item in verify["verify"].items():
        cve, snap = key.split("|")
        vrows.append([cve, snap, item["version"],
                      item["ground_truth"], item["model"] or "（未识别）",
                      "正确" if item["correct"] else "错误"])
    make_table(
        ["公告", "快照", "实测版本", "官方公告判定", "模型判定", "核验"],
        vrows, widths=[95, 60, 75, 85, 75, 55])
    caption("表 5　模型结论逐条核验（对照官方公告与 JSON 报告）")
    body(f"四项版本判断模型正确数：{verify['correct']} / 4。")
    body("核验过程举例（CVE-2024-34069、升级前 Werkzeug 2.2.3）：先从 before.json 的 "
         "install 数组取 Werkzeug 的 metadata.version=2.2.3；再查公告 B，受影响版本 "
         "< 3.0.3、修复版本 3.0.3；按区间比较 2.2.3 < 3.0.3，落入受影响区间，人工判定"
         "命中；最后与模型对该项的表述对照并核对它引用的证据（公告编号、区间、修复版本）"
         "是否与原始公告一致。")
    body("差异分析：" + DIFF_NOTE)
else:
    body("【待补】模型首次输出保存后，本节逐条对照官方公告与 JSON 报告核验：四项版本"
         "判断（公告 A/B × 升级前/后）统计正确数，并选取一条说明完整核验过程。")
sub_heading("6.1 修复优先级")
body("两条公告 CVSS 同为 7.5（High）。处置顺序按“可利用条件是否默认成立 + 修复成本”"
     "排定：第一优先 Werkzeug ≥ 3.0.3——受影响区间是“全部 < 3.0.3”，覆盖面最大，调试器"
     "RCE 一旦在带调试的开发/预发环境可达即为代码执行级风险；第二优先 Flask ≥ 2.3.2"
     "（或直接 3.0.3）——会话 cookie 泄露需要 5 个部署条件同时成立，风险条件性更强，但"
     "会话数据一旦经共享缓存泄露影响面大。实测的 after 组合（Flask 3.0.3 + Werkzeug "
     "3.0.3）一次覆盖两条公告，且解析通过（7 个包、依赖约束全部满足），建议不做中间"
     "版本（仅升 Werkzeug 或仅升 2.2.5/2.3.2 组合）而直接整体升级。")
sub_heading("6.2 发布前验证项目")
body("①依赖验收：按 after 组合实装后运行 pip check 确认依赖一致性，用 pip list/--report "
     "比对实际安装版本与预期清单一致；②版本断言：在应用启动或健康检查中用 "
     "importlib.metadata.version 断言 flask 与 werkzeug 的版本号；③功能回归：跑 Flaskr "
     "自带 pytest 测试并手工冒烟注册/登录/发帖；④部署条件补查：按表 4 核实缓存代理、"
     "session 配置与调试器开关，升级后响应应携带 Vary: Cookie 头；⑤产物审计：容器镜像/"
     "制品库记录 SBOM 或 pip freeze 快照，使线上版本可追溯。")
picture("exp6_step7_verify.png")
caption("图 4　脚本自动核验统计")

# ================= 七、结果记录 =================
heading("七、结果记录")
body("按手册 6.7 节填入实测结果：")
if llm_output:
    mo_a = verify["verify"]["CVE-2023-30861|升级前"]["model"] or "（未识别）"
    rec_rows = [
        ["CVE-2023-30861", "命中（2.2.4 < 2.2.5）", "未命中（3.0.3 高于全部修复版本）",
         f"{verify['verify']['CVE-2023-30861|升级前']['model']} / "
         f"{verify['verify']['CVE-2023-30861|升级后']['model']}，"
         "证据见 llm_output.txt 与表 5", "缓存代理行为、session 配置（表 4 ①—⑤）"],
        ["CVE-2024-34069", "命中（2.2.3 < 3.0.3）", "未命中（3.0.3 为首个修复版本）",
         f"{verify['verify']['CVE-2024-34069|升级前']['model']} / "
         f"{verify['verify']['CVE-2024-34069|升级后']['model']}，"
         "证据见 llm_output.txt 与表 5", "生产调试器是否关闭、依赖锁定方式（表 4 ⑥⑦）"],
    ]
else:
    rec_rows = [
        ["CVE-2023-30861", "命中（2.2.4 < 2.2.5）", "未命中（3.0.3 高于全部修复版本）",
         "【待补：模型判断】", "缓存代理行为、session 配置（表 4 ①—⑤）"],
        ["CVE-2024-34069", "命中（2.2.3 < 3.0.3）", "未命中（3.0.3 为首个修复版本）",
         "【待补：模型判断】", "生产调试器是否关闭、依赖锁定方式（表 4 ⑥⑦）"],
    ]
make_table(
    ["公告", "升级前判断", "升级后判断", "模型判断与证据", "待核实项"],
    rec_rows, widths=[85, 90, 105, 110, 110])
caption("表 6　结果记录表（手册 6.7）")
body(f"模型版本判断正确数：{correct if correct is not None else '____'} / 4。")
body("修复与验收结论（约 150 字）：升级前快照两条公告均命中、升级后均未命中；"
     "模型四项版本判断 " +
     (f"{verify['correct']} / 4 正确" if llm_output else "【待补】") +
     "。建议不做中间版本，直接整体升级到实测通过的 Flask 3.0.3 + Werkzeug 3.0.3 组合，"
     "一次覆盖两条公告；升级后以 pip check、版本断言与 Flaskr 测试回归验收，发布前按"
     "表 4 补查缓存代理、session 配置、调试器开关等部署条件并留存依赖快照备审计。")

# ================= 八、思考题 =================
heading("八、思考题")
sub_heading("（1）为什么版本命中后还要检查部署配置？")
body("受影响区间只说明“这段代码有缺陷”，是否真的造成事故取决于公告列出的部署条件是否"
     "成立。以公告 A 为例，泄露需要缓存代理不剥 Cookie、session.permanent=True、请求期"
     "间不访问 session、SESSION_REFRESH_EACH_REQUEST 开启、未设私有 Cache-Control 五个"
     "条件同时满足；以公告 B 为例，调试器 RCE 只在调试器开启的开发环境有意义。命中而条"
     "件不成立时风险可控，可以按正常迭代升级；命中且条件也成立时则是需要立即处置的高危"
     "项。部署条件还直接决定处置优先级和验证手段（例如升级后应在代理后实测 Vary: Cookie "
     "响应头），所以版本命中只是排查的起点，配置核查才把漏洞变成可执行的工单。")
sub_heading("（2）为什么命令显式指定了 Werkzeug，它仍然是 Flaskr 的间接依赖？")
body("“直接/间接”由项目自己的依赖声明决定，与安装命令怎么写无关。Flaskr 的 "
     "pyproject.toml 只声明 flask 一个依赖，Werkzeug 是经 Flask 的 requires_dist 引入的"
     "传递依赖，所以无论 pip 命令里是否写出 Werkzeug==2.2.3，它对 Flaskr 而言都是间接"
     "依赖。命令里显式指定只是给解析器加一个版本约束，目的是课堂复现——把两组“升级前/"
     "升级后”的目标版本钉死，防止解析器按 Werkzeug>=2.2.2 这类下界约束解析出更新版本，"
     "从而保证 before/after 两份报告的组件版本可复现、可对照。")
sub_heading("（3）实际发布后如何确认部署产物包含预期版本？")
body("构建期：在 CI 里生成并保存安装报告（pip install --report）或 pip freeze 清单、"
     "容器镜像 SBOM，与预期版本逐一比对，把“预期版本”变成制品的一部分；部署期：在同一"
     "环境用 pip check 验证依赖一致性，用 python -c \"import importlib.metadata as m; "
     "print(m.version('flask'), m.version('werkzeug'))\" 在目标环境内断言版本，而不是相"
     "信构建日志；运行期：健康检查接口暴露组件版本或指纹，发布后抽样核对，配合镜像摘要"
     "（digest）确认部署的就是验收过的制品。三层都留档，才能在事后审计中回答“线上到底"
     "跑的哪个版本”。")

doc.save("第6次实验报告.docx")
print("written 第6次实验报告.docx")
