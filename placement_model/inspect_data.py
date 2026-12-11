import pandas as pd
import matplotlib.pyplot as plt
from xgboost import XGBClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import precision_score, recall_score, f1_score
from sklearn.metrics import roc_curve, roc_auc_score
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, classification_report
df = pd.read_csv("../data/placement/student_placement_train.csv")

print("First 5 Rows:")
print(df.head())

print("\nDataset Shape:")
print(df.shape)

print("\nColumn Names:")
print(df.columns.tolist())

print("\nMissing Values:")
print(df.isnull().sum())

# Separate features and target

X = df.drop(columns=['placed', 'student_id'])
y = df['placed']

print("Features Shape:", X.shape)
print("Target Shape:", y.shape)
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("Training Data:", X_train.shape)
print("Testing Data:", X_test.shape)

# Separate numerical and categorical columns

numeric_cols = X_train.select_dtypes(
    include=['number']
).columns

categorical_cols = X_train.select_dtypes(
    include=['object', 'str']
).columns
# Fill numerical missing values using Median

num_imputer = SimpleImputer(strategy='median')

X_train[numeric_cols] = num_imputer.fit_transform(
    X_train[numeric_cols]
)

X_test[numeric_cols] = num_imputer.transform(
    X_test[numeric_cols]
)

# Fill categorical missing values using Mode

cat_imputer = SimpleImputer(strategy='most_frequent')

if len(categorical_cols) > 0:
    X_train[categorical_cols] = cat_imputer.fit_transform(
        X_train[categorical_cols]
    )

    X_test[categorical_cols] = cat_imputer.transform(
        X_test[categorical_cols]
    )

# Check missing values

print("\nMissing Values After Handling:")
print(X_train.isnull().sum())

print("\nTesting Missing Values:")
print(X_test.isnull().sum())

# Step 4: Categorical Encoding

# Convert categorical columns into numerical columns

X_train = pd.get_dummies(
    X_train,
    columns=categorical_cols,
    dtype=int
)

X_test = pd.get_dummies(
    X_test,
    columns=categorical_cols,
    dtype=int
)

# Make training and testing columns equal
X_test = X_test.reindex(
    columns=X_train.columns,
    fill_value=0
)

print("\nAfter Encoding:")
print("Training Shape:", X_train.shape)
print("Testing Shape:", X_test.shape)

print("\nEncoded Column Names:")
print(X_train.columns.tolist())

# Step 5: Feature Scaling

scaler = StandardScaler()

X_train[numeric_cols] = scaler.fit_transform(
    X_train[numeric_cols]
)

X_test[numeric_cols] = scaler.transform(
    X_test[numeric_cols]
)

print("\nAfter Feature Scaling:")
print(X_train[numeric_cols].head())

print("\nTraining Shape:", X_train.shape)
print("Testing Shape:", X_test.shape)

# Step 6: Logistic Regression Model

# Create model
model = LogisticRegression(
    max_iter=1000,
    class_weight="balanced"
)

# Train the model
model.fit(X_train, y_train)

print("\nLogistic Regression Model Trained Successfully!")

# Predict placement
y_pred = model.predict(X_test)

# Calculate accuracy
accuracy = accuracy_score(y_test, y_pred)

print("\nModel Accuracy:", accuracy * 100, "%")

# Step 7: Random Forest Model

# Create Random Forest model
rf_model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    class_weight="balanced"
)

# Train the model
rf_model.fit(X_train, y_train)

print("\nRandom Forest Model Trained Successfully!")
# Gradient Boosting Model

gb_model = GradientBoostingClassifier(
    n_estimators=100,
    learning_rate=0.1,
    max_depth=3,
    random_state=42
)

gb_model.fit(X_train, y_train)

print("\nGradient Boosting Model Trained Successfully!")

gb_pred = gb_model.predict(X_test)
gb_prob = gb_model.predict_proba(X_test)[:, 1]

print("\nGradient Boosting Accuracy:")
print(accuracy_score(y_test, gb_pred) * 100)

print("\nGradient Boosting Confusion Matrix:")
print(confusion_matrix(y_test, gb_pred))

print("\nGradient Boosting Classification Report:")
print(classification_report(y_test, gb_pred))

print("\nGradient Boosting ROC AUC:")
print(roc_auc_score(y_test, gb_prob))
# Step 11: XGBoost Model

xgb_model = XGBClassifier(
    n_estimators=100,
    learning_rate=0.05,
    max_depth=3,
    random_state=42,
    eval_metric="logloss"
)

xgb_model.fit(X_train, y_train)

# XGBoost Predictions
xgb_pred = xgb_model.predict(X_test)
xgb_prob = xgb_model.predict_proba(X_test)[:, 1]

# XGBoost Evaluation
print("\n========== XGBOOST RESULTS ==========")

print("Accuracy:", accuracy_score(y_test, xgb_pred))

print("Confusion Matrix:")
print(confusion_matrix(y_test, xgb_pred))

print("Classification Report:")
print(classification_report(y_test, xgb_pred))

xgb_auc = roc_auc_score(y_test, xgb_prob)

print("XGBoost ROC-AUC:", xgb_auc)

# Predict placement
rf_pred = rf_model.predict(X_test)

# Calculate accuracy
rf_accuracy = accuracy_score(y_test, rf_pred)

print("\nRandom Forest Accuracy:", rf_accuracy * 100, "%")

# Compare both models
print("\nModel Comparison:")
print("Logistic Regression:", accuracy * 100, "%")
print("Random Forest:", rf_accuracy * 100, "%")

# Step 8: Model Evaluation

# Logistic Regression Evaluation
print("\nLogistic Regression Evaluation")

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

print("\nClassification Report:")
print(classification_report(y_test, y_pred))


# Random Forest Evaluation
print("\nRandom Forest Evaluation")

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, rf_pred))

print("\nClassification Report:")
print(classification_report(y_test, rf_pred))

# Step 9: ROC Curve and AUC Score

# Logistic Regression probabilities
lr_prob = model.predict_proba(X_test)[:, 1]

# Random Forest probabilities
rf_prob = rf_model.predict_proba(X_test)[:, 1]

# Calculate ROC values
lr_fpr, lr_tpr, _ = roc_curve(y_test, lr_prob)
rf_fpr, rf_tpr, _ = roc_curve(y_test, rf_prob)

# Calculate AUC scores
lr_auc = roc_auc_score(y_test, lr_prob)
rf_auc = roc_auc_score(y_test, rf_prob)

print("\nROC AUC Scores:")
print("Logistic Regression AUC:", lr_auc)
print("Random Forest AUC:", rf_auc)
print("\n===== CHECK PREDICTIONS =====")

print("Logistic Regression Predictions:")
print(pd.Series(y_pred).value_counts())

print("Random Forest Predictions:")
print(pd.Series(rf_pred).value_counts())

print("\nActual Test Values:")
print(y_test.value_counts())

print("\nLogistic Regression Probabilities:")
print(pd.Series(model.predict_proba(X_test)[:, 1]).describe())

print("\nRandom Forest Probabilities:")
print(pd.Series(rf_model.predict_proba(X_test)[:, 1]).describe())

# Plot ROC Curve
plt.figure(figsize=(8, 6))

plt.plot(
    lr_fpr, lr_tpr,
    label=f"Logistic Regression (AUC = {lr_auc:.2f})"
)

plt.plot(
    rf_fpr, rf_tpr,
    label=f"Random Forest (AUC = {rf_auc:.2f})"
)

plt.plot([0, 1], [0, 1], linestyle='--', label="Random Guess")

plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.title("ROC Curve - Placement Prediction")
plt.legend()
plt.grid()

plt.savefig("roc_curve.png")
plt.show()

# Step 10: Model Comparison

# Logistic Regression metrics
lr_accuracy = accuracy_score(y_test, y_pred)
lr_precision = precision_score(y_test, y_pred, zero_division=0)
lr_recall = recall_score(y_test, y_pred, zero_division=0)
lr_f1 = f1_score(y_test, y_pred, zero_division=0)

# Random Forest metrics
rf_accuracy = accuracy_score(y_test, rf_pred)
rf_precision = precision_score(y_test, rf_pred, zero_division=0)
rf_recall = recall_score(y_test, rf_pred, zero_division=0)
rf_f1 = f1_score(y_test, rf_pred, zero_division=0)

# Display comparison
print("\n========== MODEL COMPARISON ==========")

print("\nLogistic Regression:")
print("Accuracy:", lr_accuracy)
print("Precision:", lr_precision)
print("Recall:", lr_recall)
print("F1 Score:", lr_f1)

print("\nRandom Forest:")
print("Accuracy:", rf_accuracy)
print("Precision:", rf_precision)
print("Recall:", rf_recall)
print("F1 Score:", rf_f1)

# Select best model based on F1 Score
# Step 10: Gradient Boosting 5-Fold Cross-Validation
print("\n===== CV CODE STARTED =====")
print("\n===== CV CODE COMPLETED =====")

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

gb_cv_scores = cross_val_score(
    gb_model,
    X_train,
    y_train,
    cv=cv,
    scoring="roc_auc",
    n_jobs=-1
)
print("CV Scores Variable:", gb_cv_scores)
print("CV Scores Type:", type(gb_cv_scores))
print("CV Scores Length:", len(gb_cv_scores))

print("\n===== GRADIENT BOOSTING 5-FOLD CROSS-VALIDATION =====")
print("Fold ROC-AUC Scores:", gb_cv_scores)
print("Mean ROC-AUC:", gb_cv_scores.mean())
print("Standard Deviation:", gb_cv_scores.std())

# Step 10.1: Compare Models Using ROC-AUC

# Calculate Gradient Boosting AUC
gb_auc = roc_auc_score(y_test, gb_prob)

print("\n========== ROC-AUC MODEL COMPARISON ==========")

print("Logistic Regression AUC:", lr_auc)
print("Random Forest AUC:", rf_auc)
print("Gradient Boosting AUC:", gb_auc)

# Select best model based on ROC-AUC
auc_scores = {
    "Logistic Regression": lr_auc,
    "Random Forest": rf_auc,
    "Gradient Boosting": gb_auc
}

best_model_name = max(auc_scores, key=auc_scores.get)

if best_model_name == "Logistic Regression":
    best_model = model
elif best_model_name == "Random Forest":
    best_model = rf_model
else:
    best_model = gb_model

print("\nBest Model:", best_model_name)
print("Best ROC-AUC:", auc_scores[best_model_name])


# Step 10.1: Diagnostic Check

print("\n========== PLACEMENT DISTRIBUTION ==========")

print("\nPlacement Distribution:")
print(df['placed'].value_counts())

print("\nPlacement Percentage:")
print(df['placed'].value_counts(normalize=True) * 100)

print("\nTraining Target Distribution:")
print(y_train.value_counts())

print("\nTesting Target Distribution:")
print(y_test.value_counts())

print("\nModel Classes:")
print("Logistic Regression:", model.classes_)
print("Random Forest:", rf_model.classes_)

print("\n===== PLACEMENT COUNT =====")
print(df['placed'].value_counts())

print("\n===== PLACEMENT PERCENTAGE =====")
print(df['placed'].value_counts(normalize=True) * 100)

print("\n===== TRAINING COUNT =====")
print(y_train.value_counts())

print("\n===== TESTING COUNT =====")
print(y_test.value_counts())

# Step 11: Check Prediction Probabilities

print("\n===== PREDICTION COUNTS =====")

print("Logistic Regression:")
print(pd.Series(y_pred).value_counts())

print("\nRandom Forest:")
print(pd.Series(rf_pred).value_counts())

print("\n===== ACTUAL TEST DATA =====")
print(y_test.value_counts())

print("\n===== LOGISTIC REGRESSION PROBABILITIES =====")
print(pd.Series(model.predict_proba(X_test)[:, 1]).describe())

print("\n===== RANDOM FOREST PROBABILITIES =====")
print(pd.Series(rf_model.predict_proba(X_test)[:, 1]).describe())

print("\n===== PREDICTION COUNTS =====")

print("Logistic Regression:")
print(pd.Series(y_pred).value_counts())

print("\nRandom Forest:")
print(pd.Series(rf_pred).value_counts())

print("\n===== ACTUAL TEST DATA =====")
print(y_test.value_counts())

print("\n===== LOGISTIC REGRESSION PROBABILITIES =====")
print(pd.Series(model.predict_proba(X_test)[:, 1]).describe())

print("\n===== RANDOM FOREST PROBABILITIES =====")
print(pd.Series(rf_model.predict_proba(X_test)[:, 1]).describe())

print("\n===== PREDICTION COUNTS =====")
print("Logistic Regression:")
print(pd.Series(y_pred).value_counts())

print("\nRandom Forest:")
print(pd.Series(rf_pred).value_counts())

print("\n===== ACTUAL TEST DATA =====")
print(y_test.value_counts())

print("\n===== LOGISTIC REGRESSION PROBABILITIES =====")
print(pd.Series(model.predict_proba(X_test)[:, 1]).describe())

print("\n===== RANDOM FOREST PROBABILITIES =====")
print(pd.Series(rf_model.predict_proba(X_test)[:, 1]).describe())

print("\n===== PREDICTION COUNTS =====")
print("Logistic Regression:")
print(pd.Series(y_pred).value_counts())

print("\nRandom Forest:")
print(pd.Series(rf_pred).value_counts())

print("\n===== ACTUAL TEST DATA =====")
print(y_test.value_counts())

print("\n===== LOGISTIC REGRESSION PROBABILITIES =====")
print(pd.Series(model.predict_proba(X_test)[:, 1]).describe())

print("\n===== RANDOM FOREST PROBABILITIES =====")
print(pd.Series(rf_model.predict_proba(X_test)[:, 1]).describe())
print("\n===== FEATURE CORRELATION WITH PLACEMENT =====")

correlation = df.drop(columns=["student_id"]).corr(numeric_only=True)

print(correlation["placed"].sort_values(ascending=False))
print("\n===== PLACEMENT WISE AVERAGE SCORES =====")

print(
    df.groupby("placed")[
        ["cgpa", "coding_score", "aptitude_score",
         "technical_score", "mock_interview_score"]
    ].mean()
)
print("\n===== PLACEMENT LABEL CHECK =====")

print("Placed students:")
print(df[df["placed"] == 1][
    ["cgpa", "coding_score", "technical_score"]
].head(10))

print("\nNot Placed students:")
print(df[df["placed"] == 0][
    ["cgpa", "coding_score", "technical_score"]
].head(10))
print("\n===== PLACEMENT FEATURE COMPARISON =====")

features = [
    "cgpa",
    "coding_score",
    "aptitude_score",
    "technical_score",
    "communication_score",
    "internships_count",
    "projects_count",
    "mock_interview_score"
]

for feature in features:
    print(f"\n{feature}")
    print(df.groupby("placed")[feature].mean())
    print("\n===== DUPLICATE CHECK =====")
print("Duplicate rows:", df.duplicated().sum())

print("\n===== PLACEMENT DISTRIBUTION BY GENDER =====")
print(pd.crosstab(df["gender"], df["placed"], normalize="index") * 100)

print("\n===== PLACEMENT DISTRIBUTION BY DOMAIN =====")
print(pd.crosstab(df["preferred_domain"], df["placed"], normalize="index") * 100)

# ==========================================
# FEATURE IMPORTANCE AND INFORMATION CHECK
# ==========================================

from sklearn.feature_selection import mutual_info_classif

print("\n===== MUTUAL INFORMATION ANALYSIS =====")

mi_scores = mutual_info_classif(
    X_train,
    y_train,
    random_state=42
)

mi_results = pd.Series(
    mi_scores,
    index=X_train.columns
).sort_values(ascending=False)

print("\nTop 15 Important Features:")
print(mi_results.head(15))

print("\n===== FEATURE IMPORTANCE ANALYSIS =====")

gb_importance = pd.Series(
    gb_model.feature_importances_,
    index=X_train.columns
).sort_values(ascending=False)

print("\nTop 15 Gradient Boosting Features:")
print(gb_importance.head(15))

print("\n===== TARGET DISTRIBUTION CHECK =====")
print(y_train.value_counts(normalize=True))
