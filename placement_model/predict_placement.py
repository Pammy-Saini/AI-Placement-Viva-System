
import pandas as pd
import numpy as np
import joblib

# Load trained model
model = joblib.load("best_placement_model.pkl")

# Load original dataset to identify input columns
df = pd.read_csv("../data/placement/student_placement_train.csv")

# Remove ID and target columns
X = df.drop(columns=["student_id", "placed"], errors="ignore")

student_data = {}

print("\n===== STUDENT PLACEMENT PREDICTION =====")
print("Enter student details below.")
print("Press Enter to skip a value.\n")

for column in X.columns:

    if pd.api.types.is_numeric_dtype(X[column]):
        value = input(f"Enter {column}: ")

        if value.strip() == "":
            student_data[column] = np.nan
        else:
            try:
                student_data[column] = float(value)
            except ValueError:
                print("Invalid number. Using missing value.")
                student_data[column] = np.nan

    else:
        categories = X[column].dropna().unique().tolist()
        print(f"Available {column} options: {categories}")

        value = input(f"Enter {column}: ")
        student_data[column] = value if value.strip() else np.nan

# Convert input into DataFrame
student_df = pd.DataFrame([student_data])

# Predict placement
prediction = model.predict(student_df)[0]
probability = model.predict_proba(student_df)[0][1]

print("\n===== PREDICTION RESULT =====")

if prediction == 1:
    print("Prediction: PLACED")
else:
    print("Prediction: NOT PLACED")

print("Estimated placement probability:", round(probability * 100, 2), "%")

print("\nPrediction Completed!")
