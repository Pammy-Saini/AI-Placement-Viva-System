def generate_14day_roadmap(weak_subjects):
    """
    Generates a targeted 14-day improvement schedule based on diagnosed weak subjects.
    """
    if not weak_subjects:
        weak_subjects = ["Data Structures & Algorithms", "Operating Systems", "Aptitude"]
        
    w1 = weak_subjects[0] if len(weak_subjects) > 0 else "Data Structures & Algorithms"
    w2 = weak_subjects[1] if len(weak_subjects) > 1 else "Operating Systems"
    w3 = weak_subjects[2] if len(weak_subjects) > 2 else "Computer Networks"
    
    schedule = [
        # Phase 1: Days 1-4 (Foundational Remediation on Primary Weakness)
        {
            "day": 1,
            "focus": f"Core Foundations: {w1}",
            "tasks": [
                f"Review theoretical fundamentals and cheat sheets for {w1}.",
                "Solve 3 beginner-to-intermediate conceptual problems.",
                "Take a 10-minute diagnostic self-quiz."
            ],
            "phase": "Foundations"
        },
        {
            "day": 2,
            "focus": f"Deep Dive: {w1} Edge Cases",
            "tasks": [
                f"Analyze common interview questions in {w1}.",
                "Implement 2 practical code examples / architecture walkthroughs.",
                "Note down 5 tricky corner-cases."
            ],
            "phase": "Foundations"
        },
        {
            "day": 3,
            "focus": f"Secondary Subject Kickoff: {w2}",
            "tasks": [
                f"Revise key definitions, architecture diagrams, and core rules in {w2}.",
                "Attempt 10 topic-wise MCQs to test retention.",
                "Review solutions for any incorrect answers."
            ],
            "phase": "Foundations"
        },
        {
            "day": 4,
            "focus": f"Cross-Topic Drill: {w1} + {w2}",
            "tasks": [
                f"Solve 2 medium difficulty problems combining concepts of {w1}.",
                f"Review 5 high-frequency viva questions in {w2}.",
                "Practice explaining the answers out loud."
            ],
            "phase": "Foundations"
        },
        # Phase 2: Days 5-9 (Application & Problem Solving)
        {
            "day": 5,
            "focus": f"Tertiary Weakness Focus: {w3}",
            "tasks": [
                f"Study primary protocols, algorithms, or design patterns for {w3}.",
                "Create a one-page summary mind-map.",
                "Solve 8 practice problems."
            ],
            "phase": "Practice & Application"
        },
        {
            "day": 6,
            "focus": "Adaptive Viva Simulation #1",
            "tasks": [
                f"Launch the AI Adaptive Viva Arena on {w1}.",
                "Target reaching at least Medium difficulty rating.",
                "Read the AI answer evaluation feedback and refine responses."
            ],
            "phase": "Practice & Application"
        },
        {
            "day": 7,
            "focus": "Timed Technical Speed Test",
            "tasks": [
                "Complete a 30-minute timed mixed assessment (Aptitude + Technical).",
                "Measure accuracy under time pressure.",
                "Identify lingering speed bottlenecks."
            ],
            "phase": "Practice & Application"
        },
        {
            "day": 8,
            "focus": f"Advanced Problem Solving: {w1}",
            "tasks": [
                f"Tackle 3 Hard-tier interview scenarios in {w1}.",
                "Focus on optimization: minimize time and space complexity.",
                "Document trade-offs."
            ],
            "phase": "Practice & Application"
        },
        {
            "day": 9,
            "focus": f"System & Concept Synthesis: {w2} & {w3}",
            "tasks": [
                f"Tie together concepts from {w2} and {w3} in realistic system contexts.",
                "Write clear bullet explanations for top 5 viva traps."
            ],
            "phase": "Practice & Application"
        },
        # Phase 3: Days 10-14 (Mock Interview Mastery & Re-Assessment)
        {
            "day": 10,
            "focus": "Voice-Enabled Viva Arena Drill",
            "tasks": [
                "Switch on Voice Mode in Adaptive Viva Arena.",
                "Answer 5 consecutive questions verbally without reading notes.",
                "Review keyword coverage and fluency score."
            ],
            "phase": "Interview Readiness"
        },
        {
            "day": 11,
            "focus": "Resume & ATS Tuning",
            "tasks": [
                "Scan updated resume text using the ATS Analyzer.",
                "Incorporate newly practiced skills with proof of projects.",
                "Target an ATS score of 80%+."
            ],
            "phase": "Interview Readiness"
        },
        {
            "day": 12,
            "focus": "Full-Length Adaptive Technical Viva",
            "tasks": [
                "Take a full multi-subject 10-question Adaptive Viva session.",
                "Target achieving Hard difficulty and 75%+ score.",
                "Review and revise any flagged areas."
            ],
            "phase": "Interview Readiness"
        },
        {
            "day": 13,
            "focus": "Final Placement Readiness Re-Evaluation",
            "tasks": [
                "Re-run the Placement Readiness Predictor with updated assessment scores.",
                "Compare progress vs initial diagnostic score.",
                "Check company tier fitment qualification."
            ],
            "phase": "Interview Readiness"
        },
        {
            "day": 14,
            "focus": "Placement Drive Ready: Final Polish",
            "tasks": [
                "Review cheat sheets and star behavioral stories.",
                "Export complete candidate readiness report card.",
                "Ready for on-campus and off-campus recruitment drives!"
            ],
            "phase": "Interview Readiness"
        }
    ]
    return {
        "target_weak_areas": [w1, w2, w3],
        "total_days": 14,
        "schedule": schedule
    }
