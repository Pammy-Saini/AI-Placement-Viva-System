
import pandas as pd
import joblib

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report
)

# Load trained model
model = joblib.load("best_placement_model.pkl")

# Load test dataset
test_data = pd.read_csv(
    "../data/placement/placement_test_data.csv"
)

X_test = test_data.drop("placed", axis=1)
y_test = test_data["placed"]

# Predictions
predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)[:, 1]

# Evaluation
print("\n===== MODEL EVALUATION =====")

print("Accuracy:", accuracy_score(y_test, predictions))
print("Precision:", precision_score(
    y_test, predictions, zero_division=0
))
print("Recall:", recall_score(
    y_test, predictions, zero_division=0
))
print("F1 Score:", f1_score(
    y_test, predictions, zero_division=0
))
print("ROC-AUC:", roc_auc_score(y_test, probabilities))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, predictions))

print("\nClassification Report:")
print(classification_report(
    y_test, predictions, zero_division=0
))

print("\nEvaluation Completed Successfully!")
