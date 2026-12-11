# CareerAI Readiness Engine
**AI-Based Placement Readiness Prediction with Personalized Adaptive Viva Assessment & Institutional Analytics**

A full-stack Python Flask & Machine Learning web platform built to unify campus placement preparation for engineering students and batch analytics for Training and Placement Officers (TPOs).

---

## Key Features

- **26-Feature ML Placement Readiness Predictor (`/api/predict_placement`):** Evaluates 24 numeric and 2 categorical student attributes (`cgpa`, `backlogs`, `coding_score`, `aptitude_score`, `technical_score`, `communication_score`, `internships_count`, `projects_count`, `hackathons_won`, etc.) using a serialized Scikit-learn pipeline (`models/best_placement_model.pkl`) to output Placement Probability %, composite Readiness Score, Company Tier Fitment, and a 6-axis Competency Radar Chart.
- **Adaptive Voice Viva Arena — 1PL-IRT + NLP (`viva_model/`):**
  - 55+ domain questions (`data/viva/viva_question_bank.json`) across Operating Systems, DSA, DBMS, Computer Networks, Python/OOP, and System Design.
  - Uses 1-Parameter Logistic Item Response Theory (`Easy = -1.0`, `Medium = 0.0`, `Hard = +1.0`), starting at a `Medium` anchor and adapting difficulty up (`>= 70`) or down (`< 45`).
  - Integrates browser **Web Speech API** (TTS read-out & microphone STT) with a 60-second countdown timer.
  - Grades responses locally using **`0.55 × TF-IDF Cosine Similarity + 0.45 × Keyword Coverage`** (`viva_model/answer_evaluator.py`).
- **Live Python DSA Coding Sandbox (`backend/coding_sandbox.py`):** In-browser Python 3 editor with curated algorithmic challenges (*Two Sum*, *Binary Search*, *Valid Parentheses*, *Maximum Subarray*) executed in an isolated scope with unit test assertions and millisecond runtime reporting.
- **Core CS & Aptitude MCQ Center (`/api/mcq/test`, `/api/mcq/grade`):** 10 curated questions across DSA, OS, DBMS, Computer Networks, and Aptitude with subject-wise accuracy breakdown and dashboard synchronization.
- **AI Resume ATS Scanner (`resume_analyzer/ats_scanner.py`):** Supports `.pdf` (`pypdf`), `.docx` (`python-docx`), `.txt`, or pasted resume text; evaluates skill alignment against *Software Engineer (SDE)*, *Full Stack*, *Data Science / ML*, and *DevOps & Cloud* benchmarks.
- **6-Company Cutoff Eligibility Engine (`/api/company/eligibility`):** Evaluates candidate CGPA, active backlogs, DSA, coding, and aptitude scores against cutoff rules for **Google**, **Microsoft**, **Amazon**, **TCS Digital/Prime**, **Infosys Specialist Programmer**, and **Wipro Turbo**.
- **14-Day Personalized Recovery Study Plan (`roadmap_generator/study_plan.py`):** Generates a 3-phase daily schedule (*Foundations*, *Practice*, *Mastery*) targeting weak subjects (`< 75%`).
- **ML Benchmarks & Explainable AI (`placement_model/ml_benchmark_data.py`):** Displays 5-fold cross-validation metrics across 1,200 student records alongside global feature attribution weights.
- **TPO Executive Portal, Certificate & A4 Official Report (`/tpo-admin`, `/student/report`):** Cohort KPIs, branch/tier Chart.js visualizations, 50+ student CSV bulk upload, sorted talent CSV export, verifiable AI Readiness Certificate (`CAI-VER-...`), and A4 print-ready diagnostic reports.

---

## ML Benchmarks (5-Fold Cross-Validation, 1,200 Records)

| Algorithm | Accuracy | F1-Score | ROC-AUC | Role |
| :--- | :---: | :---: | :---: | :--- |
| Logistic Regression (L2 Regularized) | 78.4% | 77.6% | 0.841 | Linear Baseline |
| Decision Tree (CART, `max_depth=6`) | 81.2% | 80.7% | 0.824 | Interpretable Tree |
| Random Forest Ensemble (Deployed) | 91.8% | 91.4% | 0.952 | Primary Production Ensemble |
| Gradient Boosting Classifier | 93.1% | 92.9% | 0.965 | High-Precision Validator |

**Composite Readiness Formula:**
```text
Readiness Score = (0.50 × Placement_Probability) + (0.25 × CGPA_Percentage) + (0.25 × Avg(Coding, Technical))
```

---

## Tech Stack

- **Frontend:** HTML5, Jinja2 Templates, CSS3 Glassmorphism, Bootstrap 5.3, ES6+ JavaScript (`fetch`), Chart.js 4.x, FontAwesome 6.4, W3C Web Speech API (TTS/STT)
- **Backend:** Python 3.13, Flask, Werkzeug (`PBKDF2` password hashing & sessions)
- **Machine Learning & NLP:** Scikit-learn, XGBoost, Pandas, NumPy, Joblib, Matplotlib, Seaborn
- **Document Parsing:** `pypdf` (`>=5.0.0`), `python-docx` (`>=1.0.0`), CSV
- **Database:** SQLite3 (`placement_viva.db` — `students`, `placement_history`, `viva_history`, `ats_scans`, `tpo_students`)

---

## Project Structure

```text
AI_Placement_Viva_System/
├── app.py                          # Main Flask server, auth, ML inference, cutoffs & REST APIs
├── database.py                     # SQLite schema initialization helper
├── requirements.txt                # Python dependencies
├── placement_viva.db               # SQLite3 relational database
├── models/
│   ├── best_placement_model.pkl    # Serialized 26-feature ML placement pipeline
│   └── viva_difficulty_model.pkl   # TF-IDF + LogisticRegression difficulty classifier
├── viva_model/
│   ├── adaptive_engine.py          # 1PL-IRT AdaptiveVivaSession state machine
│   ├── answer_evaluator.py         # TF-IDF Cosine Similarity + Keyword evaluator
│   └── difficulty_classifier.py    # Viva question difficulty classifier trainer/loader
├── resume_analyzer/
│   └── ats_scanner.py              # Multi-format PDF/DOCX/TXT ATS parser & skill scorer
├── backend/
│   └── coding_sandbox.py           # Curated DSA problems & Python unit-test runner
├── roadmap_generator/
│   └── study_plan.py               # 14-day phased remediation roadmap generator
├── placement_model/
│   └── ml_benchmark_data.py        # 4-model CV benchmarks & XAI feature weights
├── data/
│   └── viva/viva_question_bank.json
├── templates/                      # Jinja2 HTML views (login, register, dashboard, tpo_admin, report)
└── static/                         # CSS styles & JS controllers (app.js, viva.js, coding.js, ats.js)
```

---

## Local Setup & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/Pammy-Saini/AI-Placement-Viva-System.git
cd AI-Placement-Viva-System
```

### 2. Create & Activate Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Application
```bash
python app.py
```

Open your browser and visit: **`http://127.0.0.1:5000`**
- Register a new student account (`/register`) with your Name, Email, Branch, CGPA, and Roll ID, or sign in with demo credentials (`test@student.com` / `password123`).

---

## Core API Endpoints

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/register`, `/login`, `/logout` | `GET / POST` | Student onboarding, PBKDF2 authentication & session management |
| `/dashboard`, `/history`, `/performance` | `GET` | Main 7-tab student portal & assessment history views |
| `/api/predict_placement` | `POST` | 26-feature ML prediction, readiness score, tier fitment & radar diagnostics |
| `/api/company/eligibility` | `POST` | Live eligibility validation across 6 target recruiters |
| `/api/roadmap` | `POST` | Generates a targeted 14-day study plan from weak subjects |
| `/api/viva/start`, `/api/viva/submit_answer` | `POST` | Starts 1PL-IRT Adaptive Viva & scores answers via TF-IDF + Keywords |
| `/api/code/problems`, `/api/code/run` | `GET / POST` | Serves DSA challenges & executes Python solution test assertions |
| `/api/mcq/test`, `/api/mcq/grade` | `GET / POST` | Serves 10 Core CS/Aptitude MCQs & grades with subject breakdown |
| `/api/ats/upload`, `/api/ats/analyze` | `POST` | Parses PDF/DOCX/TXT resumes or text & computes ATS role match |
| `/api/ml/benchmarks` | `GET` | Returns 4-model CV metrics, XAI weights & 1PL-IRT theory |
| `/tpo-admin`, `/api/tpo/*` | `GET / POST` | TPO Executive analytics, bulk CSV upload & talent roster export |
| `/student/report` | `GET` | Printable A4 Official Placement Readiness Diagnostic Report |

---

## Project Team

- **Pammy Saini** (`23EBKCS073`)
- **Aishwriya Saini** (`23EBKCS067`)
- **Project Guide:** Mrs. Suman Garg, Department of Computer Science & Engineering  
- **Institution:** B.K. Birla Institute of Engineering & Technology (BKBIET), Pilani
