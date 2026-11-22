# -*- coding: utf-8 -*-
"""实验六（期末作业）　Flaskr 软件依赖审查与修复验收

在空目录的 PowerShell 中运行（手册 6.5 节）：
    python exp6.py
可选：先 $env:DEEPSEEK_API_KEY = "你的密钥" 以启用大模型审查步骤。

流程：抓取 Flaskr 官方 pyproject.toml → 创建虚拟环境 → 按手册执行两条
pip install --dry-run --report 命令，生成升级前/后依赖解析报告（before.json /
after.json）→ 提取包名、版本与分发链接，核对 Flaskr→Flask→Werkzeug 依赖链 →
抓取两条官方漏洞公告（GitHub Advisory API，与 GHSA 公告页同源）→ 打印人工排查
依据 → 调用大模型审查（未设置密钥时自动跳过）→ 用公告与 JSON 报告逐条核验
模型结论，统计四项版本判断正确数。
密钥只从环境变量 DEEPSEEK_API_KEY 读取，不出现在任何输出与交付文件中。
"""

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

OUT = Path("exp6_results")
OUT.mkdir(exist_ok=True)

FLASKR_PYPROJECT = ("https://raw.githubusercontent.com/pallets/flask/main/"
                    "examples/tutorial/pyproject.toml")
GHSA_URL = "https://api.github.com/advisories/{}"
OSV_URL = "https://api.osv.dev/v1/vulns/{}"

# 手册 6.5 节步骤 2 的两条命令（复现用固定版本约束）
BEFORE_PINS = ["Flask==2.2.4", "Werkzeug==2.2.3"]
AFTER_PINS = ["Flask==3.0.3", "Werkzeug==3.0.3"]

# 两条官方公告（GHSA 编号与 CVE 编号、官网链接）
ADVISORIES = [
    {"id": "GHSA-m2qf-hxjv-5gpq", "cve": "CVE-2023-30861", "pkg": "flask",
     "repo": "pallets/flask",
     "url": "https://github.com/pallets/flask/security/advisories/GHSA-m2qf-hxjv-5gpq"},
    {"id": "GHSA-2g68-c3qc-8985", "cve": "CVE-2024-34069", "pkg": "werkzeug",
     "repo": "pallets/werkzeug",
     "url": "https://github.com/pallets/werkzeug/security/advisories/GHSA-2g68-c3qc-8985"},
]

# 手册 6.5 节步骤 6 给出的提示词
PROMPT = ("请审查 Flaskr 的两组依赖快照。根据我提供的版本、公告与项目材料，"
          "逐条输出公告编号、升级前后是否命中、判断依据、待核实配置及处置建议。"
          "对照受影响范围和明确列出的修复版本。生产配置缺失时写\u201c资料不足\u201d，"
          "说明需要补查什么。")

BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-flash"  # 与实验五一致的课程指定模型


class Tee:
    """同时输出到终端与日志文件，保证截图与日志一致。"""

    def __init__(self, path: Path) -> None:
        self.file = open(path, "w", encoding="utf-8")

    def write(self, text: str) -> None:
        sys.__stdout__.write(text)
        self.file.write(text)

    def flush(self) -> None:
        sys.__stdout__.flush()
        self.file.flush()


def banner(title: str) -> None:
    print("\n===== " + title + " =====")


def fetch(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={
        "User-Agent": "python-urllib (course experiment)",
        "Accept": "application/vnd.github+json",
    })
    return urllib.request.urlopen(req, timeout=timeout).read()


def _vkey(v: str) -> tuple:
    parts = []
    for seg in v.strip().split("."):
        num = "".join(ch for ch in seg if ch.isdigit())
        parts.append(int(num) if num else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def in_range(version: str, spec: str) -> bool:
    """判断 version 是否落在 '>= 2.3.0, < 2.3.2' 这类区间内（公告字段解析）。"""
    ok = True
    for cond in spec.split(","):
        cond = cond.strip()
        for op in (">=", "<=", "==", ">", "<"):
            if cond.startswith(op):
                num = cond[len(op):].strip()
                break
        else:
            op, num = "==", cond
        a, b = _vkey(version), _vkey(num)
        ok = ok and {"<": a < b, "<=": a <= b, ">=": a >= b,
                     ">": a > b, "==": a == b}[op]
    return ok


def run(cmd: list[str]) -> None:
    print("$ " + " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    for line in (r.stdout + r.stderr).splitlines():
        print("  " + line)
    if r.returncode != 0:
        raise SystemExit(f"命令失败（返回码 {r.returncode}）：{cmd[:3]}...")


def venv_python() -> Path:
    """返回虚拟环境里的 python.exe；没有就按手册创建（优先 py -3.12）。"""
    vp = Path(".venv/Scripts/python.exe")
    if vp.exists():
        print("虚拟环境 .venv 已存在，跳过创建")
        return vp
    if shutil.which("py"):
        run(["py", "-3.12", "-m", "venv", ".venv"])
    else:  # 手册：系统只有 python 命令时
        run([sys.executable, "-m", "venv", ".venv"])
    return vp


def pip_report(vp: Path, pins: list[str], report: str) -> None:
    """手册 6.5 节步骤 2：生成依赖解析报告（已存在则跳过，便于断点续跑）。"""
    if Path(report).exists():
        print(f"{report} 已存在，跳过该条 pip 命令")
        return
    run([str(vp), "-m", "pip", "install", "--dry-run", "--ignore-installed",
         "--only-binary=:all:", f"--report={report}"] + pins)


def show_report(name: str) -> list[dict]:
    """手册步骤 3/4：显示包名、版本、分发链接，并返回精简清单。"""
    data = json.loads(Path(name).read_text(encoding="utf-8"))
    print(f"\n{name} 解析出的安装清单（共 {len(data['install'])} 个包）：")
    pkgs = []
    for item in data["install"]:
        md = item["metadata"]
        url = item["download_info"]["url"]
        print(f"  {md['name']} {md['version']}\n      {url}")
        pkgs.append({"name": md["name"], "version": md["version"], "url": url})
    return pkgs


def flask_requires_dist(name: str) -> None:
    """手册步骤 4：查看 Flask 的 metadata.requires_dist，核对依赖链。"""
    data = json.loads(Path(name).read_text(encoding="utf-8"))
    for item in data["install"]:
        if item["metadata"]["name"].lower() == "flask":
            print("\nFlask 的 metadata.requires_dist（直接声明）：")
            for d in item["metadata"].get("requires_dist", []):
                print("  " + d)
            return


def fetch_advisory(adv: dict) -> dict:
    """抓取官方公告（GitHub Advisory API；失败时退回 OSV 同源镜像）。"""
    try:
        raw = fetch(GHSA_URL.format(adv["id"]))
        d = json.loads(raw)
        ranges = []
        for v in d["vulnerabilities"]:
            fpv = v.get("first_patched_version")
            fixed = fpv if isinstance(fpv, str) else (fpv or {}).get("identifier")
            ranges.append((v["vulnerable_version_range"], fixed))
        cvss = (d.get("cvss") or {}).get("score")
        severity = d.get("severity")
    except Exception as e:
        print(f"  GitHub Advisory API 失败（{e}），改用 OSV 镜像")
        d = json.loads(fetch(OSV_URL.format(adv["id"])))
        ranges = []
        for aff in d.get("affected", []):
            if aff.get("package", {}).get("name", "").lower() != adv["pkg"]:
                continue
            for rg in aff.get("ranges", []):
                introduced, fixed = "0", None
                for ev in rg.get("events", []):
                    introduced = ev.get("introduced", introduced)
                    fixed = ev.get("fixed", fixed)
                if fixed:
                    low = "" if _vkey(introduced) == (0, 0, 0) \
                        else f">= {introduced}, "
                    ranges.append((f"{low}< {fixed}", fixed))
        sev_list = d.get("severity") or []
        severity = next((s.get("score") for s in sev_list
                         if "CVSS_V3" in str(s.get("type"))), None)
        cvss = None
    # 手册链接的是仓库公告页：其"受影响版本"一栏可能只粗显示一段区间，
    # 与 GitHub 全局漏洞库的精确区间交叉核对并记录差异（修复版本一致）。
    repo_ranges = None
    try:
        rd = json.loads(fetch(f"https://api.github.com/repos/{adv['repo']}"
                              f"/security-advisories/{adv['id']}"))
        repo_ranges = [v.get("vulnerable_version_range")
                       for v in rd.get("vulnerabilities", [])]
    except Exception as e:
        print(f"  仓库公告接口读取失败（{e}），跳过交叉核对")
    out = {"ghsa": adv["id"], "cve": adv["cve"], "package": adv["pkg"],
           "url": adv["url"], "summary": d.get("summary"),
           "severity": severity, "cvss": cvss,
           "ranges": ranges, "repo_page_ranges": repo_ranges,
           "description": d.get("description")}
    (OUT / f"advisory_{adv['cve'].replace('CVE-', 'CVE')}.json").write_text(
        json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


HIT_WORDS = ["命中", "受影响", "存在漏洞", "有漏洞", "在受影响范围", "属于受影响"]
MISS_WORDS = ["未命中", "不受影响", "不在受影响", "不命中", "已修复", "无影响",
              "不在漏洞", "已不在", "低于影响", "超出受影响"]


def judge_line(line: str) -> str | None:
    """一行结论的关键词归类（先查否定词，避免'不受影响'误判为'受影响'）。"""
    low = line.lower()
    if any(w in low for w in MISS_WORDS):
        return "未命中"
    if any(w in low for w in HIT_WORDS):
        return "命中"
    return None


def extract_model_judgments(text: str) -> dict:
    """从模型首次输出里逐条提取四个版本判断。

    兼容两种常见写法：小节标题“### 升级前（…）”后跟“**是否命中**：是/否”的
    分行列表，以及“升级前…命中…，升级后…未命中…”的同句写法。
    """
    result = {}

    def scan_window(lines: list[str], start: int) -> tuple[str | None, str]:
        for ln in lines[start:start + 8]:
            if "是否命中" in ln:
                tail = ln.split("是否命中", 1)[1]
                if re.search(r"[：:]\s*[*>#\s]*是", tail):
                    return "命中", ln.strip()
                if re.search(r"[：:]\s*[*>#\s]*否", tail):
                    return "未命中", ln.strip()
            j = judge_line(ln)
            if j:
                return j, ln.strip()
        return None, ""

    ids = [a["cve"] for a in ADVISORIES]
    for i, cid in enumerate(ids):
        start = text.find(cid)
        if start < 0:
            continue
        end = text.find(ids[i + 1]) if i + 1 < len(ids) else len(text)
        seg = text[start:end if end > start else len(text)]
        lines = seg.splitlines()
        for label, other in (("升级前", "升级后"), ("升级后", "升级前")):
            idx = next((k for k, ln in enumerate(lines)
                        if label in ln and other not in ln), None)
            if idx is None:
                idx = next((k for k, ln in enumerate(lines) if label in ln),
                           None)
            judgment, evidence = scan_window(lines, idx) if idx is not None \
                else (None, "")
            if judgment is None:  # 同句写法兜底：整行切片归类
                for ln in lines:
                    if label in ln:
                        piece = ln.split(label, 1)[1].split(other)[0]
                        judgment = judge_line(piece) or judge_line(ln)
                        if judgment:
                            evidence = ln.strip()
                            break
            result[f"{cid}|{label}"] = {"judgment": judgment,
                                        "evidence": evidence}
    return result


def main() -> None:
    sys.stdout = Tee(OUT / "exp6_log.txt")

    banner("步骤 1：查看 Flaskr 项目依赖声明")
    raw = fetch(FLASKR_PYPROJECT).decode("utf-8")
    (OUT / "pyproject_flaskr.toml").write_text(raw, encoding="utf-8")
    print("已抓取官方 pyproject.toml 并存档：")
    print(raw)
    deps = re.findall(r'dependencies\s*=\s*\[(.*?)\]', raw, re.S)
    if deps:
        for d in re.findall(r'"([^"]+)"', deps[0]):
            print("直接依赖：", d)

    banner("步骤 2：创建虚拟环境并生成升级前/后依赖解析报告")
    vp = venv_python()
    run([str(vp), "-m", "pip", "install", "--upgrade", "pip"])
    pip_report(vp, BEFORE_PINS, "before.json")
    pip_report(vp, AFTER_PINS, "after.json")
    print("确认生成：",
          [n for n in ("before.json", "after.json") if Path(n).exists()])
    shutil.copy("before.json", OUT / "before.json")
    shutil.copy("after.json", OUT / "after.json")

    banner("步骤 3：显示两份报告的包名、版本与分发链接")
    before = show_report("before.json")
    after = show_report("after.json")
    banner("步骤 4：核对 Flaskr → Flask → Werkzeug 依赖链")
    flask_requires_dist("before.json")

    banner("步骤 5：抓取两条官方漏洞公告（人工排查依据）")
    advisories = [fetch_advisory(a) for a in ADVISORIES]

    def _norm(rs):
        return sorted(str(r).replace(" ", "") for r in rs)
    truth = {}
    for adv in advisories:
        print(f"\n{adv['cve']}（{adv['ghsa']}）  包：{adv['package']}  "
              f"CVSS {adv['cvss']}（{adv['severity']}）")
        print("  摘要：", adv["summary"])
        print("  受影响范围与修复版本（GitHub 全局漏洞库）：")
        for rg, fixed in adv["ranges"]:
            print(f"    {rg}  →  修复版本 {fixed}")
        if adv["repo_page_ranges"] and \
                _norm(adv["repo_page_ranges"]) != _norm(r for r, _ in adv["ranges"]):
            print("  交叉核对：仓库公告页“受影响版本”一栏显示为 "
                  + "；".join(adv["repo_page_ranges"])
                  + "，与全局库精确区间粗细不同，修复版本一致（详见报告）")
        print("  原文链接：", adv["url"])
    # 四项版本判断（人工排查标准答案，依据公告区间）
    for adv in advisories:
        pkg = adv["package"].lower()
        for snapshot, snaps in (("升级前", before), ("升级后", after)):
            ver = next(p["version"] for p in snaps
                       if p["name"].lower() == pkg)
            hit = any(in_range(ver, rg) for rg, _ in adv["ranges"])
            truth[f"{adv['cve']}|{snapshot}"] = {
                "version": ver, "judgment": "命中" if hit else "未命中"}
    print("\n人工排查表（依据公告区间逐项判定）：")
    for k, v in truth.items():
        print(f"  {k.replace('|', '　')}：{v['version']} → {v['judgment']}")
    (OUT / "manual_review.json").write_text(
        json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")

    banner("步骤 6：调用大模型审查（保存完整输入与首次输出）")
    api_key = os.getenv("DEEPSEEK_API_KEY")
    material = (
        "项目背景：Flaskr 是 Flask 官方教程博客示例，pyproject.toml 仅声明一个直接"
        f"依赖 flask（{FLASKR_PYPROJECT}），Werkzeug 由 Flask 引入；生产部署配置未随"
        "课堂快照提供。\n"
        f"升级前解析报告（before.json）目标组件：Flask {truth['CVE-2023-30861|升级前']['version']}"
        f"（直接依赖），Werkzeug {truth['CVE-2024-34069|升级前']['version']}（间接依赖）。\n"
        f"升级后解析报告（after.json）目标组件：Flask {truth['CVE-2023-30861|升级后']['version']}"
        f"（直接依赖），Werkzeug {truth['CVE-2024-34069|升级后']['version']}（间接依赖）。\n")
    for adv in advisories:
        material += (f"公告 {adv['cve']}（{adv['ghsa']}，{adv['url']}）：包 {adv['package']}；"
                     f"受影响版本（GitHub 全局漏洞库精确区间）" + "；".join(rg for rg, _ in adv["ranges"]) +
                     "；修复版本 " + "、".join(f for _, f in adv["ranges"]))
        if adv["repo_page_ranges"] and \
                _norm(adv["repo_page_ranges"]) != _norm(r for r, _ in adv["ranges"]):
            material += ("；注：公告仓库页受影响一栏粗显示为 "
                         + "、".join(adv["repo_page_ranges"])
                         + "（全局库与仓库页修复版本一致）")
        material += (f"；CVSS {adv['cvss']}（{adv['severity']}）；"
                     f"漏洞说明：{adv['summary']}。\n")
    full_input = PROMPT + "\n\n材料：\n" + material
    (OUT / "llm_input.txt").write_text(full_input, encoding="utf-8")
    print(full_input)

    model_info, model_text, usage = None, "", None
    if not api_key:
        print("\n未设置 DEEPSEEK_API_KEY 环境变量，跳过大模型调用；"
              "设置后重新运行本脚本即可补齐步骤 6、7。")
    else:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=BASE_URL,
                        timeout=120, max_retries=2)
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": full_input}],
            max_tokens=1500,
            extra_body={"thinking": {"type": "disabled"}},
        )
        choice = resp.choices[0]
        model_info = {"model": resp.model,
                      "finish_reason": choice.finish_reason}
        model_text = choice.message.content or ""
        usage = {"prompt": resp.usage.prompt_tokens,
                 "completion": resp.usage.completion_tokens,
                 "total": resp.usage.total_tokens}
        (OUT / "llm_output.txt").write_text(model_text, encoding="utf-8")
        print(f"\n模型 {resp.model} | finish_reason {choice.finish_reason}")
        print(model_text)
        print(f"Token 用量：输入 {usage['prompt']}，输出 {usage['completion']}，"
              f"合计 {usage['total']}")

    banner("步骤 7：用公告与 JSON 报告逐条核验模型结论")
    if not model_text:
        print("（无模型输出可核验——大模型步骤被跳过）")
        verify, correct = {}, None
    else:
        model_j = extract_model_judgments(model_text)
        verify, correct = {}, 0
        total = 0
        for k, gt in truth.items():
            mj = model_j.get(k, {"judgment": None, "evidence": ""})
            ok = mj["judgment"] == gt["judgment"]
            correct += int(ok)
            total += 1
            verify[k] = {"version": gt["version"],
                         "ground_truth": gt["judgment"],
                         "model": mj["judgment"], "correct": ok,
                         "model_evidence": mj["evidence"]}
            print(f"  {k.replace('|', '　')}：官方 {gt['judgment']} | "
                  f"模型 {mj['judgment'] or '(未识别)'} → "
                  f"{'正确' if ok else '错误'}")
            if mj["evidence"]:
                print(f"    模型依据：{mj['evidence']}")
        print(f"\n四项版本判断模型正确数：{correct} / {total}")
    (OUT / "verify.json").write_text(
        json.dumps({"verify": verify, "correct": correct, "total": 4,
                    "model": model_info, "usage": usage},
                   ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {"before": before, "after": after, "advisories": advisories,
               "manual_review": truth, "model": model_info, "usage": usage,
               "correct": correct}
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    banner("完成：结果已写入 exp6_results/")


if __name__ == "__main__":
    main()
