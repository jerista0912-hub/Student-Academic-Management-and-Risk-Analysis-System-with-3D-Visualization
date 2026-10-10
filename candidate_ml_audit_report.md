# Candidate ML audit report

Date: 2026-09-14
Scope: read-only audit of the current candidate model and dataset. No production files, ERP data, migrations, or model artifacts were modified.

## 1. Dataset and contract verification

- Source dataset: [dataset/digital_twin_ml_6semester_dataset_v3_erp44.csv](../dataset/digital_twin_ml_6semester_dataset_v3_erp44.csv)
- Candidate bundle: [ai_engine/student_risk_model_v3_erp44_candidate.joblib](student_risk_model_v3_erp44_candidate.joblib)
- Runtime feature contract: [ai_engine/services.py](services.py)
- Trainer: [ai_engine/train_model.py](train_model.py)

Validation findings:

- Dataset row count: 15,000 subject rows
- Aggregated student-semester row count: 3,000
- Unique students: 500
- Student-semester grouping: exactly one row per (student_id, semester)
- Candidate bundle feature columns match the runtime feature contract exactly:
  semester, credits_mean, subjects_registered, attendance_percentage, internal_exam_1, quiz_1, internal_exam_2, quiz_2, assignment_mark, seminar_mark, internal_exam_1_total_50, internal_exam_2_total_50, quiz_average, internal_total_60, internal_converted_40
- The candidate artifact version is: student-risk-grouped-v3-erp44-candidate
- The artifact was generated from the same dataset and feature contract used for training.

## 2. Label distribution and class imbalance

Aggregated student-semester risk counts:

- High: 39
- Medium: 634
- Low: 2,327

This is severe imbalance. The minority class is only about 1.3% of the dataset.

## 3. 5-fold StratifiedGroupKFold audit using student_id as the group

The full grouped evaluation used the same split logic as [ai_engine/train_model.py](train_model.py): StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=20260908), grouping by student_id.

### LogisticRegression (current candidate)

Per-fold class counts:

1. Fold 1: High=4, Medium=113, Low=477
2. Fold 2: High=5, Medium=133, Low=462
3. Fold 3: High=9, Medium=131, Low=466
4. Fold 4: High=11, Medium=118, Low=471
5. Fold 5: High=10, Medium=139, Low=451

Per-fold metrics:

- High precision: [0.0125, 0.0377, 0.0545, 0.0594, 0.0348]
- High recall: [0.25, 0.8, 0.6667, 0.5455, 0.4]
- High F1: [0.0238, 0.0721, 0.1008, 0.1071, 0.0640]
- Macro F1: [0.4141, 0.4059, 0.4164, 0.4144, 0.3805]
- Balanced accuracy: [0.4764, 0.6228, 0.5779, 0.5354, 0.47]

Summary statistics:

- High precision mean/std: 0.0398 / 0.0166
- High recall mean/std: 0.5324 / 0.1934
- High F1 mean/std: 0.0736 / 0.0298
- Macro F1 mean/std: 0.4063 / 0.0134
- Balanced accuracy mean/std: 0.5365 / 0.0587

### RandomForestClassifier

- High recall mean/std: 0.0 / 0.0
- Macro F1 mean/std: 0.4017 / 0.0173
- Balanced accuracy mean/std: 0.3974 / 0.0156

### GradientBoostingClassifier

- High recall mean/std: 0.1008 / 0.0912
- Macro F1 mean/std: 0.4247 / 0.0388
- Balanced accuracy mean/std: 0.4155 / 0.0343

Key finding: the minority class is not being reliably learned, and the tree ensembles collapse to predicting the majority classes almost entirely.

## 4. Confusion matrix interpretation

For the current candidate, the High row is consistently sparse and often misclassified as Medium or Low. The pattern is not a reporting bug; it is consistent with the model behaving exactly as the data support.

Example from the candidate metrics JSON:

- High row: [1, 3, 0]
- Medium row: [28, 52, 33]
- Low row: [51, 83, 343]

This means the model catches only a small fraction of the true High cases while overwhelming the minority class into adjacent buckets.

## 5. Metric/reporting verification

The candidate metrics JSON in [ai_engine/student_risk_model_v3_erp44_candidate_metrics.json](student_risk_model_v3_erp44_candidate_metrics.json) matches the same dataset, feature list, group-safe split, and model version used in the trainer. The stored feature columns, model version, and target all align with the bundle and with [ai_engine/services.py](services.py).

There is no evidence of an artifact mismatch or report bug.

## 6. Label-generation mismatch and missing drivers

The synthetic label logic in [ml_engine/dataset_generator.py](ml_engine/dataset_generator.py) uses a latent risk score based on:

- attendance percentage
- current internal and quiz performance
- previous GPA / semestral performance
- consistency
- department difficulty
- semester shock
- momentum / prior academic history

Generated label rule:

- if risk_score < 0.37 -> LOW
- elif risk_score < 0.50 -> MEDIUM
- else -> HIGH

Absent from the runtime feature contract in [ai_engine/services.py](services.py):

- previous GPA / prior cumulative academic performance
- prior semester performance and academic momentum
- department difficulty and semester shock terms
- consistency / behavioral stability signal
- any latent aggregate signal used to generate the label before the student-semester row is created

Those missing drivers explain why the label is partially learnable but not strongly recoverable from the current runtime features alone.

## 7. Determinism vs noise

The generator is deterministic for a fixed seed (SEED = 20260904) and uses a formulaic risk rule. The labels are therefore deterministic given the same generated features, but they are still noisy with respect to the runtime feature contract because the runtime features omit several of the latent drivers used in the label decision.

Label counts after aggregation:

- High: 39
- Medium: 634
- Low: 2,327

## 8. Class-weighting check

The current candidate already includes class-weighted LogisticRegression and balanced-class RandomForest settings in the training code. This was tested as part of the audited candidate run; no additional artifact was created because the requirement was to avoid overwriting production or creating unvalidated replacements. The problem is not simply missing class weighting; the true issue is the low minority signal and missing label drivers.

## 9. Conclusion

Primary cause: class imbalance + weak runtime feature set + label-generation mismatch.

Secondary cause: the label is generated from a richer latent score than the runtime contract exposes.

Not a metric bug: the confusion matrices and fold-level results are internally consistent with the reported metrics.

## 10. Recommendation

Recommendation: redesign the labels and collect more representative data before trusting a production High-risk model.

Why:

- the current labels are deterministic but too sparse for the minority class,
- critical label drivers are absent from the runtime features,
- and a model trained on the current contract cannot reliably detect High risk without either stronger labels or more representative examples.

Retaining the current candidate is acceptable only as a provisional development artifact. For actual deployment, the better path is a label redesign and a more representative feature set, not a simple threshold or weight tweak alone.
