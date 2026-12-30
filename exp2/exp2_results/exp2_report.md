# Experiment 2 Results

## Environment and data
- Python: 3.12.10; scikit-learn: 1.10.0; numpy: 2.6.0.
- Dataset: Iris, 150 samples, 4 features, 3 classes.
- Split: 70% training / 30% test, `random_state=42`, `stratify=y`.
- Training shape: (105, 4); test shape: (45, 4).

## Required results
- Best test accuracy among k = 1, 3, 5, 7, 9, 11: k=5, accuracy=0.9778.
- Decision tree: best test accuracy 0.9778 at max_depth=3.
- KNN k=5 confusion matrix (rows=true, columns=predicted):

```text
[[15  0  0]
 [ 0 15  0]
 [ 0  1 14]]
```

- KNN k=5 classification report:

```text
              precision    recall  f1-score   support

      setosa     1.0000    1.0000    1.0000        15
  versicolor     0.9375    1.0000    0.9677        15
   virginica     1.0000    0.9333    0.9655        15

    accuracy                         0.9778        45
   macro avg     0.9792    0.9778    0.9778        45
weighted avg     0.9792    0.9778    0.9778        45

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
