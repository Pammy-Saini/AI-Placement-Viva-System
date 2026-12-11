import os
import json
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report

def get_viva_questions_path():
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    return os.path.join(base, 'data', 'viva', 'viva_question_bank.json')

def train_difficulty_classifier():
    path = get_viva_questions_path()
    with open(path, 'r', encoding='utf-8') as f:
        questions = json.load(f)
        
    texts = []
    labels = []
    for q in questions:
        # Combine question text, topic, and subject for rich semantic features
        text = f"{q['question']} {q['topic']} {q['subject']} {' '.join(q.get('keywords', []))}"
        texts.append(text)
        labels.append(q['difficulty'])
        
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), stop_words='english', min_df=1)),
        ('clf', LogisticRegression(max_iter=500, random_state=42))
    ])
    
    pipeline.fit(texts, labels)
    
    # Save model
    models_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'models'))
    os.makedirs(models_dir, exist_ok=True)
    out_path = os.path.join(models_dir, 'viva_difficulty_model.pkl')
    joblib.dump(pipeline, out_path)
    print(f"Trained Viva Difficulty Classifier on {len(texts)} questions. Saved to: {out_path}")
    return pipeline

class DifficultyClassifier:
    def __init__(self):
        models_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'models'))
        out_path = os.path.join(models_dir, 'viva_difficulty_model.pkl')
        if not os.path.exists(out_path):
            self.pipeline = train_difficulty_classifier()
        else:
            self.pipeline = joblib.load(out_path)

    def predict(self, question_text, topic="", subject=""):
        combined = f"{question_text} {topic} {subject}"
        pred = self.pipeline.predict([combined])[0]
        probs = self.pipeline.predict_proba([combined])[0]
        classes = self.pipeline.classes_
        prob_dict = {cls: round(float(p) * 100, 1) for cls, p in zip(classes, probs)}
        return {
            "predicted_difficulty": pred,
            "confidence": prob_dict
        }

if __name__ == '__main__':
    train_difficulty_classifier()
