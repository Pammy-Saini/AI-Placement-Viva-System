import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def clean_text(text):
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    return text.strip()

def evaluate_viva_answer(student_answer, expected_answer, keywords=None):
    """
    Evaluates student viva answer using:
    1. TF-IDF Cosine Similarity against model answer
    2. Key technical terms presence and coverage
    3. Length and conceptual depth penalty/bonus
    """
    if not student_answer or len(student_answer.strip()) < 3:
        return {
            "score": 0.0,
            "semantic_similarity": 0.0,
            "keyword_match_ratio": 0.0,
            "matched_keywords": [],
            "missing_keywords": keywords or [],
            "feedback": "No answer provided or answer is too short.",
            "verdict": "Incorrect"
        }
        
    c_student = clean_text(student_answer)
    c_expected = clean_text(expected_answer)
    
    # 1. Cosine Similarity via TF-IDF
    vectorizer = TfidfVectorizer(stop_words='english')
    try:
        tfidf = vectorizer.fit_transform([c_student, c_expected])
        sim = float(cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0])
    except Exception:
        sim = 0.0
        
    # 2. Keyword Coverage
    keywords = keywords or []
    matched_kws = []
    missing_kws = []
    for kw in keywords:
        clean_kw = clean_text(kw)
        if clean_kw in c_student:
            matched_kws.append(kw)
        else:
            missing_kws.append(kw)
            
    kw_ratio = len(matched_kws) / max(1, len(keywords)) if keywords else 0.5
    
    # 3. Composite Score Calculation (0 to 100)
    # 55% similarity + 45% keyword coverage
    raw_score = (sim * 0.55 + kw_ratio * 0.45) * 100.0
    
    # Adjust for very thorough answers that mention almost all keywords
    if kw_ratio >= 0.8:
        raw_score = max(raw_score, 80.0)
    elif kw_ratio >= 0.5 and sim >= 0.3:
        raw_score = max(raw_score, 65.0)
        
    final_score = round(max(0.0, min(100.0, raw_score)), 1)
    
    if final_score >= 75.0:
        verdict = "Excellent / Correct"
        feedback = f"Great explanation! You covered key concepts: {', '.join(matched_kws[:3])}."
    elif final_score >= 50.0:
        verdict = "Partially Correct"
        feedback = f"Good start, but consider explaining: {', '.join(missing_kws[:2])} for a complete answer."
    else:
        verdict = "Needs Improvement"
        feedback = f"The answer missed critical points. Essential concepts needed: {', '.join(missing_kws[:3])}."
        
    return {
        "score": final_score,
        "semantic_similarity": round(sim * 100, 1),
        "keyword_match_ratio": round(kw_ratio * 100, 1),
        "matched_keywords": matched_kws,
        "missing_keywords": missing_kws,
        "feedback": feedback,
        "verdict": verdict
    }
