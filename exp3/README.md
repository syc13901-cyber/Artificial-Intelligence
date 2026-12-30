# 实验 3：CNN 图像分类（CIFAR-10，第三次实验，2026-10-21）

## 实验内容

用 PyTorch 在 CIFAR-10（5 万训练图 / 1 万测试图）上搭建 CNN 并系统对比：

1. 数据加载、CNN 定义与训练循环、测试集评估（基础任务）；
2. 进阶对比实验：
   - batch size：32 / 64 / 128；
   - 学习率：0.0001 / 0.001 / 0.01；
   - 数据增强（随机水平翻转 + RandomCrop）有无对比；
   - 更深的网络 `NetDeep`（156,074 参数 vs `Net` 62,006 参数）；
   - final 组合：lr=0.01 + 数据增强 + 10 epoch；另设 final_noaug 对照（同训练轮数、不加增强）。

## 关键结果（摘自 `exp3_results/summary.csv`）

| 组名 | 配置 | 测试准确率 |
|------|------|-----------|
| baseline | lr=0.001, bs=64, 2 epoch | 31.24% |
| bs32 / bs128 | 仅改 batch size | 41.52% / 17.23% |
| lr0.01 | 仅改学习率 | **53.05%** |
| lr0.0001 | 仅改学习率 | 11.34% |
| augment | 加数据增强（2 epoch） | 29.32% |
| deep | 更深网络 | 34.42% |
| **final** | lr=0.01 + 增强 + 10 epoch | **62.15%** |
| final_noaug | lr=0.01 + 10 epoch | 63.52% |

结论：学习率影响最大；2 epoch 的短训练下数据增强反而拖慢收敛。10 epoch 的 final 比 2 epoch 的基线和增强组明显提升，但本次 final（62.15%）仍略低于不加增强的 final_noaug（63.52%），因此这组数据不能证明增强已带来收益。

## 运行

```bash
python exp3.py            # CIFAR-10 自动下载到 ./data
python exp3.py --data-root ../data   # 使用已有数据目录
```

完整日志、混淆矩阵、逐类准确率、loss 曲线输出到 `exp3_results/`。

## 依赖

torch、torchvision、numpy、matplotlib（原始运行使用 CPU 版 `torch==2.14.0+cpu`、`torchvision==0.29.0+cpu`；本次已在 Python 3.12.10 下按根目录 `requirements-exp3.txt` 安装并跑通快捷模式）

## 复现说明

- 默认运行会在 CIFAR-10 全量 5 万张训练图上训练 9 组配置（其中 2 组为 10 epoch），原始日志在 32 逻辑核 CPU 上合计约 7.3 分钟；无 GPU 时自动使用 CPU，首次运行需联网下载约 170 MB 数据到 `data/`。
- 随机种子默认 42（`--seed`），但未强制 cuDNN 确定性，且数值计算随硬件、线程数和依赖版本可能有小幅波动；`exp3_results/` 中记录的是原始运行的具体结果。
- `exp3_net.pth`（baseline）和 `exp3_net_final.pth`（final）是原始运行保存的权重，模型结构分别为 `Net` 与 `Net`（final 未用深网），可加载后复测；默认入口会重新训练并覆盖这两个文件。

## 文件说明

| 文件 | 说明 |
|------|------|
| `exp3.py` | 实验源码（一键复现） |
| `exp3_net.pth` / `exp3_net_final.pth` | baseline / final 训练得到的模型权重 |
| `exp3_results/summary.csv` | 全部对比组的数值汇总 |
| `exp3_results/exp3_log*.png` | 运行日志的控制台风格截图 |
| `exp3_results/loss_curves.png` 等 | loss 曲线、混淆矩阵、逐类准确率图表 |
