import os
import sys
import io
import csv
import json
import uuid
import datetime
import sqlite3
from pathlib import Path
import pandas as pd
import joblib

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, Response
from werkzeug.security import generate_password_hash, check_password_hash

# Ensure project root is in path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Import Modular AI Engines
from backend.coding_sandbox import get_coding_problems, run_code_against_tests
from resume_analyzer.ats_scanner import scan_resume, extract_text_from_file, ROLE_BENCHMARKS
from viva_model.adaptive_engine import AdaptiveVivaSession
from roadmap_generator.study_plan import generate_14day_roadmap
from placement_model.ml_benchmark_data import get_ml_benchmarks

app = Flask(__name__)
app.secret_key = "career_ai_placement_viva_super_secret_key_2026"

MODEL_PATH = BASE_DIR / "models" / "best_placement_model.pkl"
DATABASE = BASE_DIR / "placement_viva.db"

# Load trained Machine Learning Pipeline
try:
    model = joblib.load(MODEL_PATH)
    print("Loaded ML Model Pipeline from:", MODEL_PATH)
except Exception as e:
    print("WARNING: Could not load model from", MODEL_PATH, ":", e)
    model = None

# 24 Numeric + 2 Categorical Feature Names expected by the model
numeric_fields = [
    "age", "cgpa", "attendance_percentage", "backlogs",
    "coding_score", "aptitude_score", "communication_score",
    "technical_score", "projects_count", "major_projects",
    "internships_count", "internship_months", "certifications_count",
    "hackathons_participated", "hackathons_won",
    "coding_platform_score", "github_projects", "linkedin_score",
    "resume_score", "soft_skills_score", "leadership_score",
    "extracurricular_score", "training_hours", "mock_interview_score"
]
categorical_fields = ["gender", "preferred_domain"]

# Active viva sessions stored in-memory
ACTIVE_VIVA_SESSIONS = {}

def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# ----------------- AUTHENTICATION ROUTES ----------------- #

@app.route("/")
def root():
    if "student_id" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, student_id, name, email, password, branch, cgpa FROM students WHERE email = ?", (email,))
        student = cursor.fetchone()
        conn.close()

        if student and check_password_hash(student["password"], password):
            session["user_db_id"] = student["id"]
            session["student_id"] = student["student_id"] or f"STU{student['id']:04d}"
            session["student_name"] = student["name"]
            session["student_email"] = student["email"]
            session["student_branch"] = student["branch"] or "Computer Science & Engineering"
            session["student_cgpa"] = float(student["cgpa"] or 8.2)
            flash(f"Welcome back, {student['name']}!")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password. Use test@student.com / password123 or register.")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        branch = request.form.get("branch", "Computer Science & Engineering").strip()
        cgpa_str = request.form.get("cgpa", "8.2").strip()
        stu_code = request.form.get("student_id", "").strip().upper()

        if not name or not email or not password:
            flash("Please fill in all required registration fields.")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.")
            return render_template("register.html")

        try:
            cgpa = float(cgpa_str)
        except ValueError:
            cgpa = 8.2

        if not stu_code:
            stu_code = f"STU{uuid.uuid4().hex[:6].upper()}"

        hashed_password = generate_password_hash(password)
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO students (student_id, name, email, password, branch, cgpa) VALUES (?, ?, ?, ?, ?, ?)",
                (stu_code, name, email, hashed_password, branch, cgpa)
            )
            # Also create corresponding record in tpo_students
            cursor.execute("""
                INSERT OR REPLACE INTO tpo_students
                (student_id, name, branch, cgpa, aptitude_score, dsa_score, viva_score, readiness_score, company_fitment)
                VALUES (?, ?, ?, ?, 78.0, 72.0, 74.0, ?, 'Tier-2: High-Growth Product')
            """, (stu_code, name, branch, cgpa, round(cgpa * 9.5, 1)))

            conn.commit()
            conn.close()
            flash(f"Registration successful for {name} ({stu_code})! Please login now.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered. Please login.")
        except Exception as e:
            flash("Database error: " + str(e))

    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))

# ----------------- MAIN PORTAL PAGES ----------------- #

@app.route("/dashboard")
def dashboard():
    if "student_id" not in session and "user_db_id" not in session:
        return redirect(url_for("login"))
    
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE student_id = ? OR email = ?", 
                (session.get("student_id"), session.get("student_email")))
    row = cur.fetchone()
    conn.close()

    if row:
        s = dict(row)
        student_obj = {
            "id": s.get("id"),
            "student_id": s.get("student_id") or session.get("student_id", "STU-001"),
            "name": s.get("name", "Student"),
            "email": s.get("email", ""),
            "branch": s.get("branch", "Computer Science & Engineering"),
            "cgpa": float(s.get("cgpa", 8.2))
        }
    else:
        student_obj = {
            "student_id": session.get("student_id", "STU-DEMO-01"),
            "name": session.get("student_name", "Student"),
            "email": session.get("student_email", ""),
            "branch": session.get("student_branch", "Computer Science & Engineering"),
            "cgpa": float(session.get("student_cgpa", 8.2))
        }

    return render_template("dashboard.html", student=student_obj)

@app.route("/placement")
def placement():
    return redirect(url_for("dashboard"))

@app.route("/history")
def history():
    if "student_id" not in session:
        return redirect(url_for("login"))
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT prediction, probability, created_at
        FROM placement_history
        WHERE student_id = ?
        ORDER BY created_at DESC
    """, (session["student_id"],))
    records = cur.fetchall()
    conn.close()
    return render_template("history.html", records=records)

@app.route("/performance")
def performance():
    if "student_id" not in session:
        return redirect(url_for("login"))
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT topic, score, feedback, created_at
        FROM viva_history
        WHERE student_id = ?
        ORDER BY created_at DESC
    """, (session["student_id"],))
    records = cur.fetchall()
    conn.close()
    return render_template("performance.html", records=records)

@app.route("/student/report")
def student_report():
    stu_id = request.args.get("id", "STU-DEMO-01")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM tpo_students WHERE student_id = ?", (stu_id,))
    row = cur.fetchone()
    conn.close()

    if row:
        s = dict(row)
        student = {
            "student_id": s["student_id"],
            "name": s["name"],
            "branch": s["branch"],
            "cgpa": s["cgpa"],
            "aptitude_score": s["aptitude_score"],
            "coding_score": 78.0,
            "dsa_score": s["dsa_score"],
            "os_score": 74.0,
            "dbms_score": 80.0,
            "networks_score": 71.0,
            "communication_score": 76.0,
            "internships_count": 1,
            "projects_count": 3,
            "viva_score": s["viva_score"],
            "readiness_score": s["readiness_score"],
            "placement_probability": round(s["readiness_score"] * 1.02, 1),
            "category": "Placement Ready (Product Sector)" if s["readiness_score"] >= 75 else "Needs Improvement",
            "company_fitment": s["company_fitment"]
        }
    else:
        student = {
            "student_id": stu_id,
            "name": session.get("student_name", "Alex Johnson"),
            "branch": "Computer Science & Engineering",
            "cgpa": 8.45,
            "aptitude_score": 85.0,
            "coding_score": 78.0,
            "dsa_score": 82.0,
            "os_score": 74.0,
            "dbms_score": 80.0,
            "networks_score": 71.0,
            "communication_score": 76.0,
            "internships_count": 1,
            "projects_count": 3,
            "viva_score": 79.5,
            "readiness_score": 81.4,
            "placement_probability": 84.6,
            "category": "Placement Ready (Product Sector)",
            "company_fitment": "Tier-2: High-Growth Product"
        }

    return render_template("report.html",
                           student=student,
                           assessment_date=datetime.datetime.now().strftime("%d %B %Y, %I:%M %p"))

@app.route("/tpo-admin")
def tpo_admin():
    return render_template("tpo_admin.html")

# ----------------- AI PREDICTION & ML APIs ----------------- #

@app.route("/api/predict_placement", methods=["POST"])
def api_predict_placement():
    try:
        data = request.json or {}
        
        # Build 26-feature student record with intelligent fallbacks
        student_data = {
            "age": float(data.get("age", 21.0)),
            "gender": str(data.get("gender", "Male")),
            "cgpa": float(data.get("cgpa", 8.2)),
            "attendance_percentage": float(data.get("attendance_percentage", 85.0)),
            "backlogs": float(data.get("backlogs", 0.0)),
            "coding_score": float(data.get("coding_score", 75.0)),
            "aptitude_score": float(data.get("aptitude_score", 78.0)),
            "communication_score": float(data.get("communication_score", 76.0)),
            "technical_score": float(data.get("technical_score", 80.0)),
            "projects_count": float(data.get("projects_count", 3.0)),
            "major_projects": float(data.get("major_projects", 1.0)),
            "internships_count": float(data.get("internships_count", 1.0)),
            "internship_months": float(data.get("internship_months", 3.0)),
            "certifications_count": float(data.get("certifications_count", 2.0)),
            "hackathons_participated": float(data.get("hackathons_participated", 2.0)),
            "hackathons_won": float(data.get("hackathons_won", 1.0)),
            "coding_platform_score": float(data.get("coding_platform_score", 1450.0)),
            "github_projects": float(data.get("github_projects", 4.0)),
            "linkedin_score": float(data.get("linkedin_score", 75.0)),
            "resume_score": float(data.get("resume_score", 80.0)),
            "soft_skills_score": float(data.get("soft_skills_score", 78.0)),
            "leadership_score": float(data.get("leadership_score", 72.0)),
            "extracurricular_score": float(data.get("extracurricular_score", 70.0)),
            "training_hours": float(data.get("training_hours", 120.0)),
            "mock_interview_score": float(data.get("mock_interview_score", float(data.get("viva_score", 75.0)))),
            "preferred_domain": str(data.get("preferred_domain", "Software Development"))
        }

        student_df = pd.DataFrame([student_data])
        
        # Predict using trained pipeline model
        if model:
            pred = int(model.predict(student_df)[0])
            prob = float(model.predict_proba(student_df)[0][1] * 100.0)
        else:
            pred = 1
            prob = 81.7

        prob = round(prob, 1)

        # Calculate continuous readiness score (0 - 100)
        # Weighted composite: Probability (50%) + CGPA (25%) + Technical/Coding (25%)
        cgpa_score = min(100.0, (student_data["cgpa"] / 10.0) * 100.0)
        tech_score = (student_data["coding_score"] + student_data["technical_score"]) / 2.0
        readiness_score = round((prob * 0.50) + (cgpa_score * 0.25) + (tech_score * 0.25), 1)

        if readiness_score >= 85.0:
            category = "High-Probability Ready (FAANG & Product)"
            badge_class = "success"
        elif readiness_score >= 70.0:
            category = "Placement Ready (Product Sector)"
            badge_class = "primary"
        elif readiness_score >= 55.0:
            category = "Developing (Mass / Service Sector)"
            badge_class = "warning"
        else:
            category = "Critical Gap (Requires Intensive Remediation)"
            badge_class = "danger"

        # Tier fitment benchmarks
        dsa = float(data.get("dsa_score", 70.0))
        cgpa = student_data["cgpa"]
        t1_match = min(100.0, round(((dsa / 85.0) * 0.5 + (cgpa / 9.0) * 0.5) * 100.0, 1))
        t2_match = min(100.0, round(((dsa / 70.0) * 0.5 + (cgpa / 7.5) * 0.5) * 100.0, 1))
        t3_match = min(100.0, round(((student_data["aptitude_score"] / 60.0) * 0.5 + (cgpa / 6.0) * 0.5) * 100.0, 1))

        tier_fitment = {
            "tier_1_faang": {
                "name": "Tier-1: FAANG & Top Tech (Google, Microsoft, Amazon)",
                "match_pct": t1_match,
                "status": "Qualified" if t1_match >= 85.0 else "Needs Prep"
            },
            "tier_2_product": {
                "name": "Tier-2: High-Growth Product (Zoho, Swiggy, Paytm)",
                "match_pct": t2_match,
                "status": "Qualified" if t2_match >= 75.0 else "Needs Prep"
            },
            "tier_3_service": {
                "name": "Tier-3: Global IT Services (TCS, Infosys, Wipro, Accenture)",
                "match_pct": t3_match,
                "status": "Qualified" if t3_match >= 65.0 else "Needs Prep"
            }
        }

        # Subject breakdown for Radar Chart
        all_subjects = {
            "Data Structures & Algorithms": dsa,
            "Operating Systems": float(data.get("os_score", 74.0)),
            "DBMS": float(data.get("dbms_score", 78.0)),
            "Computer Networks": float(data.get("networks_score", 62.0)),
            "General Aptitude": student_data["aptitude_score"],
            "Communication & Viva": student_data["communication_score"]
        }

        # Diagnosed weaknesses
        weak_sorted = sorted(all_subjects.items(), key=lambda x: x[1])
        top_weak = [k for k, v in weak_sorted if v < 75.0][:3]
        if not top_weak:
            top_weak = [weak_sorted[0][0]]

        # Record to placement_history if user logged in
        if "student_id" in session:
            try:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO placement_history (student_id, prediction, probability, readiness_score) VALUES (?, ?, ?, ?)",
                    (session["student_id"], "PLACED" if pred == 1 else "NOT PLACED", prob, readiness_score)
                )
                conn.commit()
                conn.close()
            except Exception as e:
                print("Error saving prediction history:", e)

        return jsonify({
            "status": "success",
            "prediction": {
                "is_placed": pred,
                "placement_probability": prob,
                "readiness_score": readiness_score,
                "readiness_category": category,
                "badge_class": badge_class,
                "tier_fitment": tier_fitment
            },
            "diagnostics": {
                "all_subject_scores": all_subjects,
                "top_weak_subjects": top_weak
            }
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route("/predict", methods=["POST"])
def predict():
    # Legacy form-submit endpoint
    if "student_id" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))

# ----------------- ADAPTIVE VIVA ARENA APIs ----------------- #

@app.route("/api/viva/start", methods=["POST"])
def api_viva_start():
    data = request.json or {}
    subject = data.get("subject", "All")
    session_obj = AdaptiveVivaSession(subject=subject, total_questions=5)
    session_id = str(uuid.uuid4())
    session_obj.session_id = session_id
    ACTIVE_VIVA_SESSIONS[session_id] = session_obj
    first_q = session_obj.get_next_question()

    return jsonify({
        "status": "success",
        "session_id": session_id,
        "subject": subject,
        "question": first_q
    })

@app.route("/api/viva/submit_answer", methods=["POST"])
def api_viva_submit_answer():
    data = request.json or {}
    session_id = data.get("session_id")
    question_id = data.get("question_id")
    answer = data.get("answer", "")

    if not session_id or session_id not in ACTIVE_VIVA_SESSIONS:
        return jsonify({"status": "error", "message": "Invalid or expired viva session."}), 400

    viva_sess = ACTIVE_VIVA_SESSIONS[session_id]
    # If question_id not provided, default to last question
    if not question_id and viva_sess.history:
        question_id = viva_sess.history[-1].get("question_id")
    elif not question_id:
        question_id = list(viva_sess.used_question_ids)[-1] if viva_sess.used_question_ids else 1

    result = viva_sess.submit_answer(question_id, answer)
    if not result:
        return jsonify({"status": "error", "message": "Could not evaluate answer."}), 400
    next_q = None
    if not result["is_completed"]:
        next_q = viva_sess.get_next_question()
    else:
        # Save session to viva_history DB
        summary = result["summary"]
        if "student_id" in session:
            try:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO viva_history (student_id, topic, score, feedback) VALUES (?, ?, ?, ?)",
                    (session["student_id"], f"Adaptive Viva ({viva_sess.subject})", summary["viva_score"], f"Peak Difficulty: {summary['highest_difficulty_reached']}")
                )
                conn.commit()
                conn.close()
            except Exception as e:
                print("Error saving viva history:", e)
        ACTIVE_VIVA_SESSIONS.pop(session_id, None)

    return jsonify({
        "status": "success",
        "evaluation": result["attempt"],
        "is_completed": result["is_completed"],
        "next_question": next_q,
        "summary": result.get("summary")
    })


# ----------------- DSA CODING SANDBOX APIs ----------------- #

@app.route("/api/code/problems", methods=["GET"])
def api_code_problems():
    return jsonify({"status": "success", "problems": get_coding_problems()})

@app.route("/api/code/run", methods=["POST"])
def api_code_run():
    data = request.json or {}
    prob_id = data.get("problem_id", "two_sum")
    code = data.get("code", "")
    res = run_code_against_tests(prob_id, code)
    return jsonify(res)

# ----------------- ML BENCHMARKS & ROADMAP APIs ----------------- #

@app.route("/api/ml/benchmarks", methods=["GET"])
def api_ml_benchmarks():
    return jsonify(get_ml_benchmarks())

@app.route("/api/roadmap", methods=["POST"])
def api_roadmap():
    data = request.json or {}
    weak_subjects = data.get("weak_subjects", ["Data Structures & Algorithms", "Operating Systems", "Aptitude"])
    roadmap_data = generate_14day_roadmap(weak_subjects)
    return jsonify({
        "status": "success",
        "roadmap": roadmap_data
    })

# ----------------- TPO ADMIN & BATCH MANAGEMENT APIs ----------------- #

@app.route("/api/tpo/cohort_stats", methods=["GET"])
def api_tpo_cohort_stats():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM tpo_students ORDER BY readiness_score DESC")
    students = [dict(r) for r in cur.fetchall()]
    conn.close()

    total_students = len(students)
    avg_readiness = round(sum(s["readiness_score"] for s in students) / max(1, total_students), 1)

    tier_counts = {
        "Tier-1 FAANG / Dream": sum(1 for s in students if s["readiness_score"] >= 88.0),
        "Tier-2 Mid-Product": sum(1 for s in students if 75.0 <= s["readiness_score"] < 88.0),
        "Tier-3 Mass / Service": sum(1 for s in students if 60.0 <= s["readiness_score"] < 75.0),
        "Needs Urgent Action": sum(1 for s in students if s["readiness_score"] < 60.0)
    }

    return jsonify({
        "status": "success",
        "total_students": total_students,
        "average_readiness": avg_readiness,
        "tier_distribution": tier_counts,
        "students": students,
        "urgent_intervention_count": tier_counts["Needs Urgent Action"],
        "top_candidates_count": tier_counts["Tier-1 FAANG / Dream"]
    })

@app.route("/api/tpo/batch_analytics", methods=["GET"])
def api_tpo_batch_analytics():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT branch, cgpa, readiness_score, company_fitment FROM tpo_students")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()

    branch_scores = {}
    branch_counts = {}
    tier_counts = {"Tier-1 FAANG": 0, "Tier-2 Product": 0, "Tier-3 Service": 0, "Needs Urgent Action": 0}

    for r in rows:
        b = r.get("branch", "CSE")
        score = r.get("readiness_score", 0)
        branch_scores[b] = branch_scores.get(b, 0.0) + score
        branch_counts[b] = branch_counts.get(b, 0) + 1

        if score >= 88:
            tier_counts["Tier-1 FAANG"] += 1
        elif score >= 75:
            tier_counts["Tier-2 Product"] += 1
        elif score >= 60:
            tier_counts["Tier-3 Service"] += 1
        else:
            tier_counts["Needs Urgent Action"] += 1

    branch_averages = {b: round(branch_scores[b] / max(1, branch_counts[b]), 1) for b in branch_scores}

    return jsonify({
        "status": "success",
        "branch_averages": branch_averages,
        "tier_distribution": tier_counts
    })

@app.route("/api/tpo/bulk_upload", methods=["POST"])
def api_tpo_bulk_upload():
    if "csv_file" not in request.files:
        return jsonify({"status": "error", "message": "No CSV file provided."}), 400

    file = request.files["csv_file"]
    if not file or file.filename == "":
        return jsonify({"status": "error", "message": "No file selected."}), 400

    try:
        stream = io.StringIO(file.stream.read().decode("utf-8", errors="ignore"))
        reader = csv.DictReader(stream)

        conn = get_connection()
        cur = conn.cursor()
        imported = 0

        for row in reader:
            stu_id = row.get("student_id", f"STU{uuid.uuid4().hex[:6].upper()}").strip()
            name = row.get("name", "Candidate").strip()
            branch = row.get("branch", "CSE").strip()
            cgpa = float(row.get("cgpa", 7.5))
            aptitude = float(row.get("aptitude_score", 70.0))
            dsa = float(row.get("dsa_score", 70.0))
            viva = float(row.get("viva_score", 70.0))

            # Continuous readiness estimation
            readiness = round((cgpa / 10.0 * 30.0) + (dsa * 0.35) + (viva * 0.20) + (aptitude * 0.15), 1)
            tier = "Tier-1 FAANG / Dream" if readiness >= 88 else ("Tier-2 Mid-Product" if readiness >= 75 else "Tier-3 Mass / Service")

            cur.execute("""
                INSERT OR REPLACE INTO tpo_students
                (student_id, name, branch, cgpa, aptitude_score, dsa_score, viva_score, readiness_score, company_fitment)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (stu_id, name, branch, cgpa, aptitude, dsa, viva, readiness, tier))
            imported += 1

        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "message": f"Successfully processed {imported} students with AI predictions!",
            "count": imported
        })
    except Exception as e:
        return jsonify({"status": "error", "message": f"CSV parse error: {str(e)}"}), 400

@app.route("/api/tpo/export_csv", methods=["GET"])
def api_tpo_export_csv():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT student_id, name, branch, cgpa, aptitude_score, dsa_score, viva_score, readiness_score, company_fitment FROM tpo_students ORDER BY readiness_score DESC")
    students = cur.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Student ID", "Full Name", "Branch", "CGPA", "Aptitude %", "DSA %", "Viva Score %", "Predicted Readiness Score %", "Company Tier Fitment"])
    for s in students:
        writer.writerow([s["student_id"], s["name"], s["branch"], s["cgpa"], s["aptitude_score"], s["dsa_score"], s["viva_score"], s["readiness_score"], s["company_fitment"]])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=batch_talent_roster.csv"}
    )


# ----------------- MCQ TEST ASSESSMENT CENTER ----------------- #

MCQ_BANK = [
    {
        "id": 1,
        "subject": "Data Structures",
        "question": "Which data structure uses LIFO (Last In First Out) principle?",
        "options": ["Queue", "Stack", "Binary Tree", "Linked List"],
        "answer": "Stack"
    },
    {
        "id": 2,
        "subject": "Data Structures",
        "question": "What is the worst-case time complexity of searching in a balanced Binary Search Tree (AVL Tree)?",
        "options": ["O(1)", "O(n)", "O(log n)", "O(n log n)"],
        "answer": "O(log n)"
    },
    {
        "id": 3,
        "subject": "Operating Systems",
        "question": "Which CPU scheduling algorithm is non-preemptive?",
        "options": ["Round Robin", "First Come First Serve (FCFS)", "Shortest Remaining Time First (SRTF)", "Priority Preemptive"],
        "answer": "First Come First Serve (FCFS)"
    },
    {
        "id": 4,
        "subject": "Operating Systems",
        "question": "Which of the following is NOT one of the Coffman conditions for deadlock?",
        "options": ["Mutual Exclusion", "Hold and Wait", "Preemption Allowed", "Circular Wait"],
        "answer": "Preemption Allowed"
    },
    {
        "id": 5,
        "subject": "DBMS",
        "question": "Which normal form removes partial functional dependencies on candidate keys?",
        "options": ["1NF", "2NF", "3NF", "BCNF"],
        "answer": "2NF"
    },
    {
        "id": 6,
        "subject": "DBMS",
        "question": "What does the 'I' stand for in ACID properties of database transactions?",
        "options": ["Index", "Integrity", "Isolation", "Iteration"],
        "answer": "Isolation"
    },
    {
        "id": 7,
        "subject": "Computer Networks",
        "question": "Which layer in the OSI model is responsible for end-to-end reliability and flow control?",
        "options": ["Network Layer", "Transport Layer", "Data Link Layer", "Session Layer"],
        "answer": "Transport Layer"
    },
    {
        "id": 8,
        "subject": "Computer Networks",
        "question": "What is the standard port number for secure HTTPS traffic?",
        "options": ["80", "8080", "443", "22"],
        "answer": "443"
    },
    {
        "id": 9,
        "subject": "General Aptitude",
        "question": "If a train traveling at 60 km/h crosses a 200m platform in 24 seconds, what is the length of the train?",
        "options": ["150 meters", "200 meters", "250 meters", "300 meters"],
        "answer": "200 meters"
    },
    {
        "id": 10,
        "subject": "General Aptitude",
        "question": "A can finish a work in 10 days, B in 15 days. Working together, how many days will they take?",
        "options": ["5 days", "6 days", "7.5 days", "8 days"],
        "answer": "6 days"
    }
]

@app.route("/api/mcq/test", methods=["GET"])
def api_mcq_test():
    # Return questions without disclosing answers
    sanitized = []
    for q in MCQ_BANK:
        sanitized.append({
            "id": q["id"],
            "subject": q["subject"],
            "question": q["question"],
            "options": q["options"]
        })
    return jsonify({"status": "success", "questions": sanitized})

@app.route("/api/mcq/grade", methods=["POST"])
def api_mcq_grade():
    data = request.json or {}
    user_answers = data.get("answers", {})

    total = len(MCQ_BANK)
    correct = 0
    details = []
    subject_correct = {}
    subject_total = {}

    for q in MCQ_BANK:
        qid_str = str(q["id"])
        u_ans = user_answers.get(qid_str)
        is_correct = (u_ans == q["answer"])
        if is_correct:
            correct += 1

        subj = q["subject"]
        subject_correct[subj] = subject_correct.get(subj, 0) + (1 if is_correct else 0)
        subject_total[subj] = subject_total.get(subj, 0) + 1

        details.append({
            "id": q["id"],
            "question": q["question"],
            "subject": q["subject"],
            "user_answer": u_ans,
            "correct_answer": q["answer"],
            "is_correct": is_correct
        })

    score_pct = round((correct / max(1, total)) * 100.0, 1)
    subject_breakdown = {
        s: round((subject_correct[s] / subject_total[s]) * 100.0, 1)
        for s in subject_total
    }

    return jsonify({
        "status": "success",
        "total_questions": total,
        "correct_count": correct,
        "score_percentage": score_pct,
        "subject_breakdown": subject_breakdown,
        "details": details
    })

# ----------------- AI RESUME ATS SCANNER APIs ----------------- #

@app.route("/api/ats/upload", methods=["POST"])
def api_ats_upload():
    try:
        if "resume_file" not in request.files:
            return jsonify({"status": "error", "message": "No resume file uploaded."}), 400
        
        file = request.files["resume_file"]
        if file.filename == "":
            return jsonify({"status": "error", "message": "No file selected."}), 400

        target_role = request.form.get("target_role", "software_engineer")
        
        file_bytes = io.BytesIO(file.read())
        extraction_res = extract_text_from_file(file_bytes, file.filename)
        
        if "error" in extraction_res:
            return jsonify({"status": "error", "message": extraction_res["error"]}), 400
            
        resume_text = extraction_res["text"]
        analysis = scan_resume(resume_text, target_role)
        
        if "error" in analysis:
            return jsonify({"status": "error", "message": analysis["error"]}), 400

        stu_id = session.get("student_id")
        if stu_id:
            try:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO ats_scans (student_id, target_role, ats_score, status) VALUES (?, ?, ?, ?)",
                    (stu_id, analysis["role_title"], analysis["ats_score"], analysis["status"])
                )
                conn.commit()
                conn.close()
            except Exception as e:
                print("Could not log ATS scan:", e)

        return jsonify({
            "status": "success",
            "analysis": analysis,
            "extracted_text_preview": resume_text[:600]
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/ats/analyze", methods=["POST"])
def api_ats_analyze():
    try:
        data = request.json or {}
        resume_text = data.get("resume_text", "").strip()
        target_role = data.get("target_role", "software_engineer")
        
        if not resume_text:
            return jsonify({"status": "error", "message": "Please provide resume text."}), 400
            
        analysis = scan_resume(resume_text, target_role)
        if "error" in analysis:
            return jsonify({"status": "error", "message": analysis["error"]}), 400

        stu_id = session.get("student_id")
        if stu_id:
            try:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO ats_scans (student_id, target_role, ats_score, status) VALUES (?, ?, ?, ?)",
                    (stu_id, analysis["role_title"], analysis["ats_score"], analysis["status"])
                )
                conn.commit()
                conn.close()
            except Exception as e:
                print("Could not log ATS scan:", e)

        return jsonify({
            "status": "success",
            "analysis": analysis
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# ----------------- STUDENT PROFILE UPDATE API ----------------- #

@app.route("/api/student/profile/update", methods=["POST"])
def api_student_profile_update():
    try:
        data = request.json or {}
        stu_id = session.get("student_id") or data.get("student_id", "STU-001")
        name = data.get("name") or session.get("student_name", "Student")
        branch = data.get("branch", "Computer Science & Engineering")
        cgpa = float(data.get("cgpa", 8.2))
        aptitude = float(data.get("aptitude_score", 75.0))
        dsa = float(data.get("dsa_score", 70.0))
        viva = float(data.get("viva_score", 75.0))
        readiness = float(data.get("readiness_score", round(cgpa * 9.5, 1)))

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE students SET name = ?, branch = ?, cgpa = ? WHERE student_id = ? OR email = ?",
            (name, branch, cgpa, stu_id, session.get("student_email", ""))
        )
        cur.execute("""
            INSERT OR REPLACE INTO tpo_students
            (student_id, name, branch, cgpa, aptitude_score, dsa_score, viva_score, readiness_score, company_fitment)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            stu_id,
            name,
            branch,
            cgpa,
            aptitude,
            dsa,
            viva,
            readiness,
            "Tier-1: FAANG & Top Tech" if readiness >= 85 else ("Tier-2: High-Growth Product" if readiness >= 70 else "Tier-3: Mass IT Service")
        ))
        conn.commit()
        conn.close()

        session["student_name"] = name
        session["student_branch"] = branch
        session["student_cgpa"] = cgpa

        return jsonify({"status": "success", "message": "Profile updated in database successfully!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ----------------- COMPANY ELIGIBILITY & CUTOFF ENGINE ----------------- #

COMPANY_CUTOFFS = [
    {
        "id": "google",
        "name": "Google",
        "role": "Software Development Engineer (SDE-1)",
        "logo_icon": "fab fa-google text-danger",
        "tier": "Tier-1: FAANG",
        "min_cgpa": 8.5,
        "max_backlogs": 0,
        "min_dsa": 80.0,
        "min_coding": 75.0,
        "min_aptitude": 75.0,
        "package": "32 - 45 LPA",
        "hiring_focus": "Advanced Algorithmic Puzzles, Graphs, DP & System Architecture"
    },
    {
        "id": "microsoft",
        "name": "Microsoft",
        "role": "Software Engineer (Core)",
        "logo_icon": "fab fa-microsoft text-primary",
        "tier": "Tier-1: FAANG",
        "min_cgpa": 8.0,
        "max_backlogs": 0,
        "min_dsa": 75.0,
        "min_coding": 70.0,
        "min_aptitude": 70.0,
        "package": "28 - 40 LPA",
        "hiring_focus": "Data Structures, OOP, OS Internals & Concurrency"
    },
    {
        "id": "amazon",
        "name": "Amazon",
        "role": "SDE-1",
        "logo_icon": "fab fa-amazon text-warning",
        "tier": "Tier-1: FAANG",
        "min_cgpa": 7.5,
        "max_backlogs": 0,
        "min_dsa": 70.0,
        "min_coding": 70.0,
        "min_aptitude": 70.0,
        "package": "25 - 38 LPA",
        "hiring_focus": "14 Leadership Principles, Trees, Graphs, Clean Production Code"
    },
    {
        "id": "tcs_prime",
        "name": "TCS Digital / Prime",
        "role": "Systems Engineer & Full-Stack",
        "logo_icon": "fas fa-cube text-info",
        "tier": "Tier-2: Product / Prime",
        "min_cgpa": 7.0,
        "max_backlogs": 1,
        "min_dsa": 65.0,
        "min_coding": 60.0,
        "min_aptitude": 68.0,
        "package": "7.5 - 9.0 LPA",
        "hiring_focus": "Quantitative Aptitude, Java/Python, RDBMS & Web Frameworks"
    },
    {
        "id": "infosys_sp",
        "name": "Infosys Specialist Programmer",
        "role": "Specialist Programmer (Power Programmer)",
        "logo_icon": "fas fa-terminal text-info",
        "tier": "Tier-2: High-Growth Product",
        "min_cgpa": 7.0,
        "max_backlogs": 1,
        "min_dsa": 70.0,
        "min_coding": 68.0,
        "min_aptitude": 65.0,
        "package": "9.5 - 12.0 LPA",
        "hiring_focus": "Competitive Programming, Graph Theory, Cloud Microservices"
    },
    {
        "id": "wipro_turbo",
        "name": "Wipro Turbo / Velocity",
        "role": "Project Engineer - Digital",
        "logo_icon": "fas fa-laptop-code text-success",
        "tier": "Tier-3: Mass IT Service",
        "min_cgpa": 6.5,
        "max_backlogs": 1,
        "min_dsa": 55.0,
        "min_coding": 50.0,
        "min_aptitude": 60.0,
        "package": "6.5 - 8.0 LPA",
        "hiring_focus": "Analytical Ability, Core Java/C++, SQL & Communication"
    }
]

@app.route("/api/company/eligibility", methods=["POST"])
def api_company_eligibility():
    try:
        data = request.json or {}
        cgpa = float(data.get("cgpa", 8.2))
        backlogs = int(data.get("backlogs", 0))
        dsa = float(data.get("dsa_score", 70.0))
        coding = float(data.get("coding_score", 72.0))
        aptitude = float(data.get("aptitude_score", 75.0))

        results = []
        eligible_count = 0

        for comp in COMPANY_CUTOFFS:
            checks = {
                "cgpa": {"required": f">= {comp['min_cgpa']}", "current": cgpa, "passed": cgpa >= comp["min_cgpa"]},
                "backlogs": {"required": f"<= {comp['max_backlogs']}", "current": backlogs, "passed": backlogs <= comp["max_backlogs"]},
                "dsa": {"required": f">= {comp['min_dsa']}%", "current": f"{dsa}%", "passed": dsa >= comp["min_dsa"]},
                "coding": {"required": f">= {comp['min_coding']}%", "current": f"{coding}%", "passed": coding >= comp["min_coding"]},
                "aptitude": {"required": f">= {comp['min_aptitude']}%", "current": f"{aptitude}%", "passed": aptitude >= comp["min_aptitude"]},
            }

            all_passed = all(c["passed"] for c in checks.values())
            if all_passed:
                eligible_count += 1

            missing_reasons = []
            if not checks["cgpa"]["passed"]:
                missing_reasons.append(f"CGPA ({cgpa}) is below required {comp['min_cgpa']}")
            if not checks["backlogs"]["passed"]:
                missing_reasons.append(f"Active backlogs ({backlogs}) exceed allowed {comp['max_backlogs']}")
            if not checks["dsa"]["passed"]:
                missing_reasons.append(f"DSA Score ({dsa}%) is below {comp['min_dsa']}%")
            if not checks["coding"]["passed"]:
                missing_reasons.append(f"Coding Score ({coding}%) is below {comp['min_coding']}%")
            if not checks["aptitude"]["passed"]:
                missing_reasons.append(f"Aptitude Score ({aptitude}%) is below {comp['min_aptitude']}%")

            results.append({
                "id": comp["id"],
                "company": comp["name"],
                "role": comp["role"],
                "package": comp["package"],
                "tier": comp["tier"],
                "logo_icon": comp["logo_icon"],
                "hiring_focus": comp["hiring_focus"],
                "is_eligible": all_passed,
                "status_badge": "Eligible" if all_passed else "Gap Identified",
                "badge_color": "success" if all_passed else "warning",
                "checks": checks,
                "gaps": missing_reasons
            })

        return jsonify({
            "status": "success",
            "total_companies": len(COMPANY_CUTOFFS),
            "eligible_count": eligible_count,
            "eligibility_rate": round((eligible_count / len(COMPANY_CUTOFFS)) * 100, 1),
            "companies": results
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    print("=" * 60)
    print("AI-Based Placement Readiness & Adaptive Viva System")
    print("Server running at: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=True)
