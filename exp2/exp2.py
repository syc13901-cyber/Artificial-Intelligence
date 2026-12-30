"""Experiment 2: Iris classification with KNN and decision trees.

Run from any directory with ``python exp2.py``.  All result tables, reports,
the run log and the decision-boundary figure are regenerated on every run.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.datasets import load_iris
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "exp2_results"
OUTPUT_DIR.mkdir(exist_ok=True)


class Tee:
    """Write the console transcript to run_log.txt as well."""

    def __init__(self, path: Path) -> None:
        self.file = open(path, "w", encoding="utf-8")

    def write(self, text: str) -> None:
        sys.__stdout__.write(text)
        self.file.write(text)

    def flush(self) -> None:
        sys.__stdout__.flush()
        self.file.flush()


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    sys.stdout = Tee(OUTPUT_DIR / "run_log.txt")

    import sklearn

    print("===== 环境信息 =====")
    print("Python:", sys.version.split()[0])
    print("scikit-learn:", sklearn.__version__)
    print("numpy:", np.__version__)

    iris = load_iris()
    X, y = iris.data, iris.target

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )
    print("训练集:", X_train.shape, "测试集:", X_test.shape)

    print("\n一、KNN 基础 k 值对比")
    knn_rows = []
    knn_accuracy = {}
    for k in [1, 3, 5, 7, 9, 11]:
        knn = KNeighborsClassifier(n_neighbors=k)
        knn.fit(X_train, y_train)
        acc = accuracy_score(y_test, knn.predict(X_test))
        knn_accuracy[k] = acc
        knn_rows.append([k, acc])
        print(f"k={k:2d}  测试集准确率: {acc:.4f}")
    write_csv(OUTPUT_DIR / "knn_k_comparison.csv",
              ["k", "test_accuracy"], knn_rows)

    print("\n二、决策树深度对比")
    tree_rows = []
    for depth in [1, 2, 3, 5, None]:
        tree = DecisionTreeClassifier(max_depth=depth, random_state=42)
        tree.fit(X_train, y_train)
        train_acc = accuracy_score(y_train, tree.predict(X_train))
        test_acc = accuracy_score(y_test, tree.predict(X_test))
        tree_rows.append([str(depth), train_acc, test_acc])
        print(f"max_depth={str(depth):4s}  训练集: {train_acc:.4f}  测试集: {test_acc:.4f}")
    write_csv(OUTPUT_DIR / "decision_tree_depth_comparison.csv",
              ["max_depth", "train_accuracy", "test_accuracy"], tree_rows)

    best_knn = KNeighborsClassifier(n_neighbors=5)
    best_knn.fit(X_train, y_train)
    y_pred = best_knn.predict(X_test)
    cm = confusion_matrix(y_test, y_pred)
    report = classification_report(
        y_test, y_pred, target_names=iris.target_names, digits=4
    )
    print("\n混淆矩阵:\n", cm)
    print("\n分类报告:\n", report)
    (OUTPUT_DIR / "confusion_matrix.txt").write_text(
        "\n".join(" ".join(str(int(v)) for v in row) for row in cm) + "\n",
        encoding="utf-8",
    )
    (OUTPUT_DIR / "classification_report.txt").write_text(report, encoding="utf-8")

    # 扩展实验 1：StandardScaler + Pipeline 与未标准化 KNN 对比。
    print("\n三、特征标准化对比")
    scaling_rows = []
    for k in [1, 3, 5, 7, 9, 11]:
        plain_knn = KNeighborsClassifier(n_neighbors=k).fit(X_train, y_train)
        scaled_knn = Pipeline([
            ("scaler", StandardScaler()),
            ("knn", KNeighborsClassifier(n_neighbors=k)),
        ]).fit(X_train, y_train)
        plain_acc = accuracy_score(y_test, plain_knn.predict(X_test))
        scaled_acc = accuracy_score(y_test, scaled_knn.predict(X_test))
        print(f"k={k:2d}  未标准化: {plain_acc:.4f}  标准化: {scaled_acc:.4f}")
        scaling_rows.append([k, f"{plain_acc:.6f}", f"{scaled_acc:.6f}"])
    write_csv(OUTPUT_DIR / "scaling_comparison.csv",
              ["k", "未标准化准确率", "标准化准确率"], scaling_rows)

    # 扩展实验 2：5 折交叉验证，与单次划分结果进行比较。
    print("\n四、5 折交叉验证")
    cv_detail_rows = []
    cv_mean_rows = []
    for k in [1, 3, 5, 7, 9, 11]:
        single_acc = knn_accuracy[k]
        cv_scores = cross_val_score(KNeighborsClassifier(n_neighbors=k), X, y, cv=5)
        cv_detail_rows.append([
            k, f"{single_acc:.6f}", f"{cv_scores.mean():.6f}",
            f"{cv_scores.std():.6f}",
        ])
        cv_mean_rows.append([k, cv_scores.mean(), cv_scores.std()])
        print(f"k={k:2d}  单次划分: {single_acc:.4f}  "
              f"5折平均: {cv_scores.mean():.4f}  标准差: {cv_scores.std():.4f}")
    write_csv(OUTPUT_DIR / "cross_validation_comparison.csv",
              ["k", "单次划分准确率", "5折平均准确率", "5折标准差"], cv_detail_rows)
    write_csv(OUTPUT_DIR / "cross_validation.csv",
              ["k", "cv_mean_accuracy", "cv_std_accuracy"], cv_mean_rows)

    # 扩展实验 3：随机种子敏感性与分层抽样对训练集类别数的影响。
    print("\n五、random_state 敏感性（KNN k=5，分层划分）")
    random_rows = []
    for state in range(8):
        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=0.3, random_state=state, stratify=y
        )
        model = KNeighborsClassifier(n_neighbors=5).fit(X_tr, y_tr)
        acc = accuracy_score(y_te, model.predict(X_te))
        random_rows.append([state, acc])
        print(f"random_state={state}: 测试集准确率 {acc:.4f}")
    write_csv(OUTPUT_DIR / "random_state_comparison.csv",
              ["random_state", "test_accuracy"], random_rows)

    print("\n六、是否分层抽样对训练集类别数的影响（random_state=42）")
    X_tr_s, _, y_tr_s, _ = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )
    X_tr_u, _, y_tr_u, _ = train_test_split(
        X, y, test_size=0.3, random_state=42
    )
    stratified_counts = np.bincount(y_tr_s, minlength=len(iris.target_names))
    unstratified_counts = np.bincount(y_tr_u, minlength=len(iris.target_names))
    stratify_rows = []
    for class_id, class_name in enumerate(iris.target_names):
        with_count = int(stratified_counts[class_id])
        without_count = int(unstratified_counts[class_id])
        stratify_rows.append([class_name, with_count, without_count])
        print(f"{class_name:10s} 分层: {with_count}  不分层: {without_count}")
    write_csv(
        OUTPUT_DIR / "stratify_class_counts.csv",
        ["class", "with_stratify_train_count", "without_stratify_train_count"],
        stratify_rows,
    )

    # 扩展实验 4：仅使用前两个特征绘制不同 k 的 KNN 决策边界。
    print("\n七、决策边界图")
    X_two = X[:, :2]
    x_min, x_max = X_two[:, 0].min() - 0.5, X_two[:, 0].max() + 0.5
    y_min, y_max = X_two[:, 1].min() - 0.5, X_two[:, 1].max() + 0.5
    xx, yy = np.meshgrid(
        np.linspace(x_min, x_max, 400),
        np.linspace(y_min, y_max, 400),
    )

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), constrained_layout=True)
    for ax, k in zip(axes, [1, 5, 11]):
        boundary_knn = KNeighborsClassifier(n_neighbors=k).fit(X_two, y)
        grid_pred = boundary_knn.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
        ax.contourf(xx, yy, grid_pred, alpha=0.25, cmap="viridis")
        for class_id, class_name in enumerate(iris.target_names):
            mask = y == class_id
            ax.scatter(
                X_two[mask, 0],
                X_two[mask, 1],
                label=class_name,
                edgecolor="black",
                linewidth=0.35,
            )
        ax.set_title(f"KNN decision boundary (k={k})")
        ax.set_xlabel(iris.feature_names[0])
        ax.set_ylabel(iris.feature_names[1])
        ax.legend(fontsize=8)

    boundary_path = BASE_DIR / "knn_decision_boundaries_k1_k5_k11.png"
    fig.savefig(boundary_path, dpi=160)
    plt.close(fig)
    print(f"决策边界图已保存：{boundary_path.name}（位于 exp2/）")

    best_k = max(knn_accuracy, key=knn_accuracy.get)
    best_depth = next(
        row for row in tree_rows if row[2] == max(r[2] for r in tree_rows)
    )
    report_md = f"""# Experiment 2 Results

## Environment and data
- Python: {sys.version.split()[0]}; scikit-learn: {sklearn.__version__}; numpy: {np.__version__}.
- Dataset: Iris, 150 samples, 4 features, 3 classes.
- Split: 70% training / 30% test, `random_state=42`, `stratify=y`.
- Training shape: {X_train.shape}; test shape: {X_test.shape}.

## Required results
- Best test accuracy among k = 1, 3, 5, 7, 9, 11: k={best_k}, accuracy={knn_accuracy[best_k]:.4f}.
- Decision tree: best test accuracy {float(best_depth[2]):.4f} at max_depth={best_depth[0]}.
- KNN k=5 confusion matrix (rows=true, columns=predicted):

```text
{cm}
```

- KNN k=5 classification report:

```text
{report}
```

## Additional comparisons
- `scaling_comparison.csv`: KNN with and without StandardScaler for each k.
- `cross_validation.csv`: 5-fold mean and standard deviation for each k.
- `cross_validation_comparison.csv`: single split versus 5-fold results.
- `random_state_comparison.csv`: KNN k=5 over `random_state` 0..7 (stratified).
- `stratify_class_counts.csv`: class counts in the training split with and without stratification.

## Interpretation points
- k=1 has low bias but is sensitive to individual samples and noise.
- Larger k values smooth the decision boundary and can underfit if k is too large.
- A deep decision tree can reach 100% training accuracy while test accuracy falls, a sign of overfitting.
- KNN depends on distance, so feature scaling can change its predictions.

## Generated files
- `knn_k_comparison.csv`
- `decision_tree_depth_comparison.csv`
- `confusion_matrix.txt`
- `classification_report.txt`
- `random_state_comparison.csv`
- `stratify_class_counts.csv`
- `scaling_comparison.csv`
- `cross_validation.csv`
- `cross_validation_comparison.csv`
- `run_log.txt`
- `../knn_decision_boundaries_k1_k5_k11.png`
"""
    (OUTPUT_DIR / "exp2_report.md").write_text(report_md, encoding="utf-8")
    print("\n全部结果已写入 exp2_results/")


if __name__ == "__main__":
    main()
