# 人工智能课程实验

本仓库收录《人工智能》课程的 6 次实验作业（含期末作业），按完成时间顺序排列。仓库包含**实验代码、输入快照、运行结果与依赖锁定文件**，不含提交给课程的实验报告文档。

| 实验 | 主题 | 关键技术 | 关键结果 | 完成日期 |
|------|------|----------|----------|----------|
| [实验 1](exp1/) | NumPy 与 PIL 图像处理基础 | 数组操作、广播、向量化；灰度/翻转/盒模糊 | — | 2026-09-26 |
| [实验 2](exp2/) | Iris 数据集分类 | KNN、决策树、5 折交叉验证 | KNN k=5 准确率 0.9778 | 2026-10-03 |
| [实验 3](exp3/) | CNN 图像分类 | PyTorch CNN、数据增强、超参对比 | CIFAR-10 测试集 62.15%（10 epoch） | 2026-10-21 |
| [实验 4](exp4/) | 文本分类与朴素贝叶斯 | TF-IDF + MultinomialNB Pipeline | 4 类 87.52% / 20 类 67.79% | 2026-10-28 |
| [实验 5](exp5/) | 大模型 API 与提示词工程 | DeepSeek API、开放式 vs 结构化 JSON 提示词 | B 组五字段全对，三次调用约 0.0010 元 | 2026-11-10 |
| [实验 6](exp6/) | 期末作业：Flaskr 依赖审查与修复验收 | pip --dry-run --report 依赖解析、GHSA 公告核对、DeepSeek 审查与逐条核验 | 升级前均命中/升级后均未命中，模型判断 4/4 | 2026-11-22 |

## 目录结构

```
├── exp1/    第一次实验：NumPy 与 PIL 图像处理基础
├── exp2/    第二次实验：Iris 的 KNN 与决策树分类
├── exp3/    第三次实验：CNN 图像分类（CIFAR-10）
├── exp4/    第四次实验：20 Newsgroups 文本分类（朴素贝叶斯）
├── exp5/    第五次实验：DeepSeek API 提示词对比
├── exp6/    第六次实验（期末作业）：Flaskr 软件依赖审查与修复验收
├── tools/   辅助脚本（实验报告与日志截图的生成管线，报告本身不入库）
├── requirements.txt        实验 1/2/4/5/6 与报告工具依赖
├── requirements-exp3.txt   实验 3 的 CPU 版 PyTorch 依赖
└── expN/expN_results/      各实验的运行日志、数值汇总与图表
```

## 环境与安装

本次复现验证环境为 **Windows 11 x64、Python 3.12.10、纯 CPU**；不需要 GPU。历史结果中实验 3/4/5 的原始运行记录为 Python 3.13.14，实验 6 为 3.12.10。所有命令行示例均为 PowerShell；依赖已在 3.12 下重新安装并通过 `pip check`。

```powershell
# 在仓库根目录创建并激活虚拟环境
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip

# 实验 1/2/4/5/6 + tools 的 Python 依赖
python -m pip install -r requirements.txt

# 实验 3：与原运行一致的 CPU 版 torch/torchvision
python -m pip install -r requirements-exp3.txt

# 可选：生成课程报告所用的 Node 依赖（npm ci 严格按 package-lock.json 安装）
cd tools
npm ci
cd ..
```

Linux/macOS 的虚拟环境激活方式为 `source .venv/bin/activate`；实验 6 的脚本已兼容 Windows 与 POSIX 虚拟环境路径。报告工具优先使用 Windows 中文字体，其他系统需自备其中一个 CJK 字体才能正常显示图中文字。

## 运行方式

```powershell
# 实验 1（读取同目录素材，所有输出写到 exp1/；可从根目录运行）
python exp1/exp1.py

# 实验 2（Iris 内置；全部 CSV、日志与摘要写到 exp2/exp2_results/）
python exp2/exp2.py

# 实验 3（CIFAR-10 自动下载到 ./data，约 170 MB；完整训练 9 组配置）
cd exp3
python exp3.py
python exp3.py --quick             # 可选快跑：2000 张、1 epoch
python exp3.py --data-root ..\data # 使用已有数据目录
cd ..

# 实验 4（20 Newsgroups 首次运行自动下载；结果全部写入 exp4_results/）
cd exp4
python exp4.py
cd ..

# 实验 5（密钥只从环境变量读取，不写入代码；未设置会明确报错）
cd exp5
$env:DEEPSEEK_API_KEY = "你的密钥"
$env:DEEPSEEK_MODEL = "deepseek-flash"   # 可选；平台模型改名时覆盖默认值
python experiment5.py
cd ..

# 实验 6/期末作业（在 exp6/ 内运行；脚本自动创建 .venv，密钥可选）
# 未设置密钥时自动跳过大模型步骤，其余步骤与快照核对仍可完成
cd exp6
$env:DEEPSEEK_API_KEY = "你的密钥"
python exp6.py
cd ..
```

数据集 Iris 由 scikit-learn 内置；CIFAR-10 和 20 Newsgroups 首次运行需要联网下载，之后使用本地缓存。实验 6 额外需要访问 PyPI、GitHub Advisory / OSV API 与 Flaskr 源码，并在当前目录创建独立的 `.venv`。

## 复现口径

- 实验 1、2、4 的数值在锁定依赖与固定随机种子下可重跑得到；实验 2、4 的完整日志、CSV/JSON 汇总和图表现已全部入库，并由对应脚本重新生成。
- 实验 3 使用随机种子 42，但不同 CPU、线程数与 PyTorch 构建之间可能有小幅数值波动；原始运行的设备、版本、每轮损失与结果见 `exp3/exp3_results/`，保存的权重可用于复核评估。
- 实验 5、6 依赖在线大模型与实时外部数据。模型输出措辞、token 数、费用和公告元数据会随时间变化，仓库保存的是当次运行的原文与快照；代码可重复实验流程，但不能保证逐字复现模型输出。实验 5/6 均不包含 API 密钥。
- 各实验的实测数值以 `expN_results/` 下的 CSV/JSON/日志文件为准，根 README 中的数字均取自这些文件。

## 说明

- 实验 3 的训练好的模型权重（`exp3_net.pth`、`exp3_net_final.pth`）随仓库保留，可直接加载复现评估；模型结构为 `exp3.py` 中的 `Net`（62,006 参数）。
- `tools/` 中的脚本用于生成提交给课程的 docx 报告和日志截图，属于个人作业管线。课程报告、排版页面截图和原始提交压缩包不入库（见 `.gitignore`）；实验复现不依赖这些报告素材，脚本与实验数值证据保留作参考。
