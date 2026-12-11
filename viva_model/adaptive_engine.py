import os
import json
import random
from viva_model.answer_evaluator import evaluate_viva_answer
from viva_model.difficulty_classifier import DifficultyClassifier

DIFFICULTY_LEVELS = ["Easy", "Medium", "Hard"]

class AdaptiveVivaSession:
    def __init__(self, subject="All", total_questions=5):
        self.subject = subject
        self.total_questions = total_questions
        self.current_difficulty = "Medium"  # CAT starting anchor
        self.history = []  # list of question attempts
        self.question_bank = self._load_questions()
        self.used_question_ids = set()
        self.classifier = DifficultyClassifier()

    def _load_questions(self):
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        path = os.path.join(base, 'data', 'viva', 'viva_question_bank.json')
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        if self.subject and self.subject != "All":
            filtered = [q for q in data if q['subject'].lower() == self.subject.lower()]
            return filtered if filtered else data
        return data

    def get_next_question(self):
        if len(self.history) >= self.total_questions:
            return None
            
        # Candidates matching current difficulty and not yet used
        candidates = [
            q for q in self.question_bank
            if q['difficulty'] == self.current_difficulty and q['id'] not in self.used_question_ids
        ]
        
        # Fallback if specific difficulty pool is exhausted
        if not candidates:
            candidates = [q for q in self.question_bank if q['id'] not in self.used_question_ids]
            
        if not candidates:
            return None
            
        selected = random.choice(candidates)
        self.used_question_ids.add(selected['id'])
        
        # Verify ML difficulty prediction
        ml_pred = self.classifier.predict(selected['question'], selected['topic'], selected['subject'])
        
        return {
            "question_id": selected['id'],
            "question": selected['question'],
            "subject": selected['subject'],
            "topic": selected['topic'],
            "difficulty": selected['difficulty'],
            "predicted_difficulty": ml_pred['predicted_difficulty'],
            "question_number": len(self.history) + 1,
            "total_questions": self.total_questions
        }

    def submit_answer(self, question_id, student_answer):
        q = next((item for item in self.question_bank if item['id'] == question_id), None)
        if not q:
            return None
            
        eval_result = evaluate_viva_answer(
            student_answer=student_answer,
            expected_answer=q['expected_answer'],
            keywords=q.get('keywords', [])
        )
        
        score = eval_result['score']
        prev_difficulty = self.current_difficulty
        
        # Adaptive difficulty transition rules (Computerized Adaptive Testing)
        if score >= 70.0:
            if self.current_difficulty == "Easy":
                self.current_difficulty = "Medium"
            elif self.current_difficulty == "Medium":
                self.current_difficulty = "Hard"
            adaptation = "Difficulty Increased (+1)"
        elif score < 45.0:
            if self.current_difficulty == "Hard":
                self.current_difficulty = "Medium"
            elif self.current_difficulty == "Medium":
                self.current_difficulty = "Easy"
            adaptation = "Difficulty Adjusted (-1)"
        else:
            adaptation = "Difficulty Maintained"
            
        attempt_record = {
            "question_id": q['id'],
            "question": q['question'],
            "subject": q['subject'],
            "difficulty": q['difficulty'],
            "student_answer": student_answer,
            "expected_answer": q['expected_answer'],
            "score": score,
            "verdict": eval_result['verdict'],
            "feedback": eval_result['feedback'],
            "matched_keywords": eval_result['matched_keywords'],
            "missing_keywords": eval_result['missing_keywords'],
            "prev_difficulty": prev_difficulty,
            "next_difficulty": self.current_difficulty,
            "adaptation": adaptation
        }
        self.history.append(attempt_record)
        
        is_completed = len(self.history) >= self.total_questions
        summary = self.get_summary() if is_completed else None
        
        return {
            "attempt": attempt_record,
            "is_completed": is_completed,
            "summary": summary
        }

    def get_summary(self):
        if not self.history:
            return None
        scores = [h['score'] for h in self.history]
        avg_score = round(sum(scores) / len(scores), 1)
        
        # Difficulty weights
        diff_weights = {"Easy": 1, "Medium": 2, "Hard": 3}
        diff_reached = max(self.history, key=lambda x: diff_weights[x['difficulty']])['difficulty']
        
        # Subject breakdown
        subject_perf = {}
        for h in self.history:
            subj = h['subject']
            if subj not in subject_perf:
                subject_perf[subj] = []
            subject_perf[subj].append(h['score'])
            
        breakdown = {k: round(sum(v) / len(v), 1) for k, v in subject_perf.items()}
        
        return {
            "total_attempted": len(self.history),
            "viva_score": avg_score,
            "highest_difficulty_reached": diff_reached,
            "final_difficulty": self.current_difficulty,
            "subject_breakdown": breakdown,
            "history": self.history
        }
