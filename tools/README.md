# tools：实验报告与截图的生成管线

本目录是完成各次实验时使用的辅助脚本，用于把 `expN_results/` 里的日志与数值汇总渲染成控制台风格截图，并生成提交给课程的 docx 实验报告。**报告本身不入库**（见根 README 与 `.gitignore`），这些脚本只说明结果图与报告是如何生产的。

| 脚本 | 用途 |
|------|------|
| `make_log_screenshots.py` | 实验 3：用 PIL 把运行日志渲染成深色控制台风格截图（中文按宽 2 折行） |
| `render_exp4_screenshots.py` | 实验 4：日志截图渲染 |
| `render_exp5_screenshots.py` | 实验 5：日志截图渲染 |
| `render_exp6_screenshots.py` | 实验 6：日志截图渲染 |
| `gen_exp6_chart.py` | 实验 6：生成升级前后版本与公告受影响区间的对照图（matplotlib，数值读自 summary.json） |
| `generate_report.js` | 实验 3 报告生成（Node `docx` 包，数值读自 exp3_results） |
| `generate_report4.js` | 实验 4 报告生成（同上，数值读自汇总文件保证与实测一致） |
| `gen_report5.py` | 实验 5 极简版报告生成（python-docx，白纸黑字无定制版式） |
| `gen_report6.py` | 实验 6 报告生成（python-docx，数值读自 summary.json / verify.json / 模型输出原文） |
| `package.json` / `package-lock.json` | Node 脚本依赖（docx、image-size），`npm ci` 后运行 |

Python 脚本使用仓库根目录 `requirements.txt` 中的 `matplotlib`、`pillow`、`python-docx`。报告生成脚本默认读取各实验目录下的 `expN_results/`（例如在 `exp6/` 中运行 `python ../tools/gen_report6.py`），或按各脚本顶部的说明准备相对路径。部分报告排版脚本还依赖未入库的个人页面截图与版式素材；这些脚本只作存档，不是复现实验本身所必需的依赖。
