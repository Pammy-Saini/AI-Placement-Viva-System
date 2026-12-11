
let radarChartInstance = null;
let currentProfile = {
    name: "Student",
    student_id: "STU-001",
    branch: "Computer Science & Engineering",
    cgpa: 8.2,
    tenth_percentage: 84.0,
    twelfth_percentage: 82.0,
    aptitude_score: 75.0,
    coding_score: 72.0,
    dsa_score: 68.0,
    os_score: 74.0,
    dbms_score: 78.0,
    networks_score: 62.0,
    communication_score: 76.0,
    internships_count: 1,
    projects_count: 3,
    viva_score: 70.0
};

// Auto-sync with logged in student if present
if (typeof window !== 'undefined' && window.LOGGED_IN_STUDENT) {
    if (window.LOGGED_IN_STUDENT.name) currentProfile.name = window.LOGGED_IN_STUDENT.name;
    if (window.LOGGED_IN_STUDENT.student_id) currentProfile.student_id = window.LOGGED_IN_STUDENT.student_id;
    if (window.LOGGED_IN_STUDENT.branch) currentProfile.branch = window.LOGGED_IN_STUDENT.branch;
    if (window.LOGGED_IN_STUDENT.cgpa) currentProfile.cgpa = parseFloat(window.LOGGED_IN_STUDENT.cgpa);
}

document.addEventListener('DOMContentLoaded', () => {
    if (typeof window !== 'undefined' && window.LOGGED_IN_STUDENT) {
        if (window.LOGGED_IN_STUDENT.name) currentProfile.name = window.LOGGED_IN_STUDENT.name;
        if (window.LOGGED_IN_STUDENT.student_id) currentProfile.student_id = window.LOGGED_IN_STUDENT.student_id;
        if (window.LOGGED_IN_STUDENT.branch) currentProfile.branch = window.LOGGED_IN_STUDENT.branch;
        if (window.LOGGED_IN_STUDENT.cgpa) currentProfile.cgpa = parseFloat(window.LOGGED_IN_STUDENT.cgpa);
    }
    initProfileForm();
    runPredictPlacement(currentProfile);
    loadCompanyEligibility(currentProfile);
    loadMCQTest();
    setupMCQSubmit();

    const recheckBtn = document.getElementById('recheckEligibilityBtn');
    if (recheckBtn) {
        recheckBtn.addEventListener('click', () => loadCompanyEligibility(currentProfile));
    }
});

function initProfileForm() {
    const form = document.getElementById('studentProfileForm');
    if (!form) return;
    
    // Populate form with currentProfile values
    for (const key in currentProfile) {
        const input = document.getElementById('input_' + key);
        if (input) input.value = currentProfile[key];
    }
    
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        for (const key in currentProfile) {
            const input = document.getElementById('input_' + key);
            if (input) currentProfile[key] = input.type === 'number' ? parseFloat(input.value) : input.value;
        }

        // Persist updated profile to SQLite DB
        fetch('/api/student/profile/update', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentProfile)
        }).catch(err => console.warn('Could not persist profile:', err));

        runPredictPlacement(currentProfile);
        loadCompanyEligibility(currentProfile);

        // Switch to dashboard tab
        const dashTab = document.getElementById('tab-dashboard-btn');
        if (dashTab) {
            const tab = new bootstrap.Tab(dashTab);
            tab.show();
        }
    });
}

async function runPredictPlacement(profile) {
    try {
        const res = await fetch('/api/predict_placement', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(profile)
        });
        const data = await res.json();
        if (data.status === 'success') {
            updateDashboardUI(data.prediction, data.diagnostics);
            fetchRoadmap(data.diagnostics.top_weak_subjects);
        }
    } catch (err) {
        console.error('Error predicting placement:', err);
    }
}

function updateDashboardUI(pred, diag) {
    // 1. Overall Readiness Circle
    const scoreVal = document.getElementById('readinessScoreValue');
    if (scoreVal) scoreVal.innerText = `${pred.readiness_score}%`;
    
    const catBadge = document.getElementById('readinessCategoryBadge');
    if (catBadge) {
        catBadge.innerText = pred.readiness_category;
        catBadge.className = `badge bg-${pred.badge_class} fs-6 py-2 px-3`;
    }
    
    const probVal = document.getElementById('placementProbValue');
    if (probVal) probVal.innerText = `${pred.placement_probability}%`;
    
    // 2. Company Tier Benchmark Progress Bars
    const tf = pred.tier_fitment;
    if (tf) {
        setTierUI('faang', tf.tier_1_faang);
        setTierUI('product', tf.tier_2_product);
        setTierUI('service', tf.tier_3_service);
    }
    
    // 3. Radar Chart of Competencies
    renderRadarChart(diag.all_subject_scores);
    
    // 4. Weak Areas & Recommendations List
    const weakList = document.getElementById('weakAreasList');
    if (weakList) {
        weakList.innerHTML = diag.top_weak_subjects.map(s => {
            const score = diag.all_subject_scores[s];
            return `<li class="list-group-item bg-transparent text-light border-secondary d-flex justify-content-between align-items-center">
                <span><i class="fas fa-exclamation-triangle text-warning me-2"></i>${s}</span>
                <span class="badge bg-danger rounded-pill">${score}%</span>
            </li>`;
        }).join('');
    }
    
    const recsList = document.getElementById('recommendationsList');
    if (recsList) {
        recsList.innerHTML = diag.recommendations.map(r => `
            <div class="d-flex align-items-start mb-2">
                <i class="fas fa-check-circle text-info mt-1 me-2"></i>
                <span class="text-light fs-6">${r}</span>
            </div>
        `).join('');
    }

    // 5. Update Certificate Modal Fields
    const certScore = document.getElementById('certReadinessScore');
    if (certScore) certScore.innerText = `${pred.readiness_score}%`;
    const certProb = document.getElementById('certPlacementProb');
    if (certProb) certProb.innerText = `${pred.placement_probability}%`;
    const certBadge = document.getElementById('certTierBadge');
    if (certBadge) {
        certBadge.innerText = pred.readiness_category;
        certBadge.className = `badge bg-${pred.badge_class}`;
    }
}

async function loadCompanyEligibility(profile) {
    const container = document.getElementById('companyEligibilityCardsContainer');
    const rateBadge = document.getElementById('companyEligibilityRateBadge');
    if (!container) return;

    try {
        const res = await fetch('/api/company/eligibility', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                cgpa: profile.cgpa,
                backlogs: profile.backlogs || 0,
                dsa_score: profile.dsa_score,
                coding_score: profile.coding_score,
                aptitude_score: profile.aptitude_score
            })
        });
        const data = await res.json();
        if (data.status === 'success') {
            if (rateBadge) {
                rateBadge.innerText = `Eligible for ${data.eligible_count} of ${data.total_companies} Companies (${data.eligibility_rate}%)`;
                rateBadge.className = `badge bg-${data.eligible_count >= 4 ? 'success' : 'primary'} fs-6 px-3 py-2`;
            }

            container.innerHTML = data.companies.map(c => `
                <div class="col-md-6 col-lg-4">
                    <div class="card bg-dark border-${c.is_eligible ? 'success' : 'secondary'} h-100 p-3 shadow-sm" style="transition: transform 0.2s; border-width: ${c.is_eligible ? '2px' : '1px'};">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <div class="d-flex align-items-center">
                                <i class="${c.logo_icon} fa-2x me-2"></i>
                                <div>
                                    <h6 class="text-light fw-bold mb-0">${c.company}</h6>
                                    <small class="text-white-50">${c.role}</small>
                                </div>
                            </div>
                            <span class="badge bg-${c.badge_color} text-uppercase px-2 py-1" style="font-size: 0.7rem;">
                                ${c.status_badge}
                            </span>
                        </div>
                        <div class="d-flex justify-content-between my-2 small text-secondary">
                            <span><i class="fas fa-money-bill-wave text-success me-1"></i>${c.package}</span>
                            <span class="badge bg-secondary bg-opacity-25 text-info">${c.tier}</span>
                        </div>
                        <div class="p-2 rounded bg-black bg-opacity-50 small mb-2 border border-secondary border-opacity-25">
                            <div class="d-flex justify-content-between text-white-50">
                                <span>Min CGPA: <strong>${c.checks.cgpa.required}</strong></span>
                                <span class="${c.checks.cgpa.passed ? 'text-success' : 'text-danger'}">
                                    ${c.checks.cgpa.passed ? '✓ Met' : '✗ ' + c.checks.cgpa.current}
                                </span>
                            </div>
                            <div class="d-flex justify-content-between text-white-50">
                                <span>Min DSA: <strong>${c.checks.dsa.required}</strong></span>
                                <span class="${c.checks.dsa.passed ? 'text-success' : 'text-danger'}">
                                    ${c.checks.dsa.passed ? '✓ Met' : '✗ ' + c.checks.dsa.current}
                                </span>
                            </div>
                            <div class="d-flex justify-content-between text-white-50">
                                <span>Min Coding: <strong>${c.checks.coding.required}</strong></span>
                                <span class="${c.checks.coding.passed ? 'text-success' : 'text-danger'}">
                                    ${c.checks.coding.passed ? '✓ Met' : '✗ ' + c.checks.coding.current}
                                </span>
                            </div>
                        </div>
                        ${c.gaps.length > 0 ? `
                            <div class="alert alert-warning py-1 px-2 mb-0 small" style="font-size: 0.75rem;">
                                <i class="fas fa-exclamation-triangle me-1"></i> ${c.gaps[0]}
                            </div>
                        ` : `
                            <div class="alert alert-success py-1 px-2 mb-0 small" style="font-size: 0.75rem;">
                                <i class="fas fa-check-circle me-1"></i> Fully Eligible for Campus Drive!
                            </div>
                        `}
                    </div>
                </div>
            `).join('');
        }
    } catch (err) {
        console.error('Error loading company eligibility:', err);
    }
}

function setTierUI(prefix, item) {
    const bar = document.getElementById(`tierBar_${prefix}`);
    const badge = document.getElementById(`tierBadge_${prefix}`);
    if (bar) {
        bar.style.width = `${item.match_pct}%`;
        bar.innerText = `${item.match_pct}% Match`;
    }
    if (badge) {
        badge.innerText = item.status;
        badge.className = `badge ${item.status === 'Qualified' ? 'bg-success' : (item.status === 'Borderline' ? 'bg-warning text-dark' : 'bg-secondary')}`;
    }
}

function renderRadarChart(scores) {
    const ctx = document.getElementById('competencyRadarChart');
    if (!ctx) return;
    
    const labels = Object.keys(scores);
    const dataVals = Object.values(scores);
    
    if (radarChartInstance) {
        radarChartInstance.destroy();
    }
    
    radarChartInstance = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Candidate Competency Profile',
                data: dataVals,
                backgroundColor: 'rgba(56, 189, 248, 0.25)',
                borderColor: '#38bdf8',
                pointBackgroundColor: '#a855f7',
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: '#38bdf8'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: { color: 'rgba(255, 255, 255, 0.1)' },
                    grid: { color: 'rgba(255, 255, 255, 0.1)' },
                    pointLabels: { color: '#94a3b8', font: { size: 12 } },
                    suggestedMin: 30,
                    suggestedMax: 100,
                    ticks: { backdropColor: 'transparent', color: '#64748b', stepSize: 20 }
                }
            },
            plugins: {
                legend: { labels: { color: '#f8fafc' } }
            }
        }
    });
}

async function fetchRoadmap(weakSubjects) {
    try {
        const res = await fetch('/api/roadmap', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ weak_subjects: weakSubjects })
        });
        const data = await res.json();
        if (data.status === 'success') {
            renderRoadmapUI(data.roadmap);
        }
    } catch (err) {
        console.error('Error fetching roadmap:', err);
    }
}

function renderRoadmapUI(roadmap) {
    const container = document.getElementById('roadmapScheduleContainer');
    if (!container) return;
    
    const schedule = Array.isArray(roadmap) ? roadmap : (roadmap && roadmap.schedule ? roadmap.schedule : []);
    if (!schedule.length) {
        container.innerHTML = '<p class="text-white-50 small p-2">No personalized schedule items generated.</p>';
        return;
    }
    
    container.innerHTML = schedule.map(d => `
        <div class="roadmap-day-item p-2 mb-2 rounded bg-dark bg-opacity-75 border border-secondary border-opacity-50">
            <div class="d-flex align-items-center mb-1">
                <span class="badge bg-info text-dark fw-bold me-2">Day ${d.day}</span>
                <h6 class="mb-0 text-light fw-semibold small">${d.focus}</h6>
                <span class="badge bg-secondary bg-opacity-25 border border-secondary ms-auto text-info" style="font-size: 0.68rem;">${d.phase}</span>
            </div>
            <ul class="text-white-50 small mb-0 ps-3 mt-1">
                ${d.tasks.map(t => `<li>${t}</li>`).join('')}
            </ul>
        </div>
    `).join('');
}

/* ---------------- MCQ TEST CENTER ---------------- */

const FALLBACK_MCQ_QUESTIONS = [
    {
        id: 1,
        subject: "Data Structures",
        question: "Which data structure uses LIFO (Last In First Out) principle?",
        options: ["Queue", "Stack", "Binary Tree", "Linked List"]
    },
    {
        id: 2,
        subject: "Data Structures",
        question: "What is the worst-case time complexity of searching in a balanced Binary Search Tree (AVL Tree)?",
        options: ["O(1)", "O(n)", "O(log n)", "O(n log n)"]
    },
    {
        id: 3,
        subject: "Operating Systems",
        question: "Which CPU scheduling algorithm is non-preemptive?",
        options: ["Round Robin", "First Come First Serve (FCFS)", "Shortest Remaining Time First (SRTF)", "Priority Preemptive"]
    },
    {
        id: 4,
        subject: "Operating Systems",
        question: "Which of the following is NOT one of the Coffman conditions for deadlock?",
        options: ["Mutual Exclusion", "Hold and Wait", "Preemption Allowed", "Circular Wait"]
    },
    {
        id: 5,
        subject: "DBMS",
        question: "Which normal form removes partial functional dependencies on candidate keys?",
        options: ["1NF", "2NF", "3NF", "BCNF"]
    },
    {
        id: 6,
        subject: "DBMS",
        question: "What does the 'I' stand for in ACID properties of database transactions?",
        options: ["Index", "Integrity", "Isolation", "Iteration"]
    },
    {
        id: 7,
        subject: "Computer Networks",
        question: "Which layer in the OSI model is responsible for end-to-end reliability and flow control?",
        options: ["Network Layer", "Transport Layer", "Data Link Layer", "Session Layer"]
    },
    {
        id: 8,
        subject: "Computer Networks",
        question: "What is the standard port number for secure HTTPS traffic?",
        options: ["80", "8080", "443", "22"]
    },
    {
        id: 9,
        subject: "General Aptitude",
        question: "If a train traveling at 60 km/h crosses a 200m platform in 24 seconds, what is the length of the train?",
        options: ["150 meters", "200 meters", "250 meters", "300 meters"]
    },
    {
        id: 10,
        subject: "General Aptitude",
        question: "A can finish a work in 10 days, B in 15 days. Working together, how many days will they take?",
        options: ["5 days", "6 days", "7.5 days", "8 days"]
    }
];

let loadedMCQQuestions = [];

async function loadMCQTest() {
    const container = document.getElementById('mcqQuestionsContainer');
    if (!container) return;
    
    // Display loading state
    container.innerHTML = `
        <div class="text-center py-4">
            <div class="spinner-border text-info" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
            <p class="text-white-50 mt-2 small"><i class="fas fa-brain me-1 text-info"></i> Loading 10 diagnostic assessment questions...</p>
        </div>
    `;

    try {
        const res = await fetch('/api/mcq/test');
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        if (data.status === 'success' && Array.isArray(data.questions) && data.questions.length > 0) {
            loadedMCQQuestions = data.questions;
        } else {
            loadedMCQQuestions = FALLBACK_MCQ_QUESTIONS;
        }
    } catch (err) {
        console.warn('Backend MCQ API delayed or unreachable, using offline question bank:', err);
        loadedMCQQuestions = FALLBACK_MCQ_QUESTIONS;
    }

    renderMCQQuestions(loadedMCQQuestions);
}

function renderMCQQuestions(questions) {
    const container = document.getElementById('mcqQuestionsContainer');
    if (!container) return;

    container.innerHTML = questions.map((q, idx) => `
        <div class="card bg-dark border-secondary mb-3 p-3 shadow-sm mcq-card" id="mcq_card_${q.id}">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="badge bg-secondary bg-opacity-75 text-info border border-secondary">
                    <i class="fas fa-tag me-1"></i>${q.subject}
                </span>
                <span class="badge bg-dark border border-secondary text-white-50">Question ${idx + 1} of ${questions.length}</span>
            </div>
            <p class="text-light fw-medium mb-3 fs-6">${q.question}</p>
            <div class="row g-2">
                ${q.options.map((opt, optIdx) => `
                    <div class="col-md-6">
                        <div class="form-check p-2 px-3 rounded border border-secondary bg-secondary bg-opacity-10 option-box" id="opt_box_${q.id}_${optIdx}" style="cursor: pointer; transition: all 0.2s ease;">
                            <input class="form-check-input me-2" type="radio" name="mcq_${q.id}" id="mcq_${q.id}_${optIdx}" value="${opt}" style="cursor: pointer;">
                            <label class="form-check-label text-light w-100" for="mcq_${q.id}_${optIdx}" style="cursor: pointer;">
                                ${opt}
                            </label>
                        </div>
                    </div>
                `).join('')}
            </div>
            <div id="mcq_feedback_${q.id}" class="mt-2 d-none"></div>
        </div>
    `).join('');
}

function setupMCQSubmit() {
    const btn = document.getElementById('submitMCQTestBtn');
    if (btn) {
        btn.addEventListener('click', handleMCQSubmission);
    }

    // Also reload when tab is selected if questions are not rendered
    const mcqTabBtn = document.getElementById('tab-mcq-btn');
    if (mcqTabBtn) {
        mcqTabBtn.addEventListener('shown.bs.tab', () => {
            const container = document.getElementById('mcqQuestionsContainer');
            if (container && (!container.children.length || container.querySelector('.spinner-border'))) {
                loadMCQTest();
            }
        });
    }
}

async function handleMCQSubmission() {
    const submitBtn = document.getElementById('submitMCQTestBtn');
    const answers = {};
    const questionsToGrade = loadedMCQQuestions.length > 0 ? loadedMCQQuestions : FALLBACK_MCQ_QUESTIONS;
    
    questionsToGrade.forEach(q => {
        const selected = document.querySelector(`input[name="mcq_${q.id}"]:checked`);
        if (selected) {
            answers[q.id] = selected.value;
        }
    });

    const answeredCount = Object.keys(answers).length;
    if (answeredCount === 0) {
        alert("Please answer at least one question before submitting.");
        return;
    }

    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Grading Test...';
    }

    try {
        const res = await fetch('/api/mcq/grade', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ answers })
        });
        const data = await res.json();
        
        if (data.status === 'success') {
            displayMCQResults(data);
        }
    } catch (err) {
        console.error('Error grading MCQs:', err);
        // Local evaluation fallback
        displayLocalMCQResults(answers, questionsToGrade);
    } finally {
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fas fa-redo me-1"></i> Retake / Re-grade Assessment';
        }
    }
}

function displayMCQResults(data) {
    const resCard = document.getElementById('mcqResultCard');
    if (resCard) {
        resCard.classList.remove('d-none');
        
        const badgeColor = data.score_percentage >= 70 ? 'success' : (data.score_percentage >= 50 ? 'warning' : 'danger');
        
        let breakdownHTML = '<div class="d-flex flex-wrap gap-2 mt-2">';
        for (const [subj, pct] of Object.entries(data.subject_breakdown || {})) {
            const pillColor = pct >= 70 ? 'bg-success' : (pct >= 50 ? 'bg-warning text-dark' : 'bg-danger');
            breakdownHTML += `<span class="badge ${pillColor} p-2">${subj}: ${pct}%</span>`;
        }
        breakdownHTML += '</div>';

        resCard.innerHTML = `
            <div class="d-flex justify-content-between align-items-center">
                <h5 class="alert-heading mb-0"><i class="fas fa-award me-2 text-warning"></i>Assessment Completed</h5>
                <span class="badge bg-${badgeColor} fs-6 py-2 px-3">${data.score_percentage}% Score</span>
            </div>
            <p class="mt-2 mb-1">
                You answered <strong>${data.correct_count} of ${data.total_questions}</strong> questions correctly.
                Your diagnostic results have been mapped into your Placement Readiness profile.
            </p>
            ${breakdownHTML}
        `;
        resCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    // Detail marking on cards
    if (Array.isArray(data.details)) {
        data.details.forEach(item => {
            const fb = document.getElementById(`mcq_feedback_${item.id}`);
            if (fb) {
                fb.classList.remove('d-none');
                if (item.is_correct) {
                    fb.innerHTML = `
                        <div class="alert alert-success py-2 px-3 mb-0 small">
                            <i class="fas fa-check-circle me-1"></i> Correct! <strong>${item.correct_answer}</strong>
                        </div>
                    `;
                } else {
                    fb.innerHTML = `
                        <div class="alert alert-danger py-2 px-3 mb-0 small">
                            <i class="fas fa-times-circle me-1"></i> Incorrect. Your answer: <strong>${item.user_answer || 'Not answered'}</strong>. Correct answer: <strong>${item.correct_answer}</strong>
                        </div>
                    `;
                }
            }
        });
    }

    // Feed into profile & recalculate readiness
    if (data.subject_breakdown) {
        if (data.subject_breakdown['General Aptitude'] !== undefined) {
            currentProfile.aptitude_score = data.subject_breakdown['General Aptitude'];
        }
        if (data.subject_breakdown['Data Structures'] !== undefined) {
            currentProfile.dsa_score = data.subject_breakdown['Data Structures'];
        }
        if (data.subject_breakdown['Operating Systems'] !== undefined) {
            currentProfile.os_score = data.subject_breakdown['Operating Systems'];
        }
        if (data.subject_breakdown['DBMS'] !== undefined) {
            currentProfile.dbms_score = data.subject_breakdown['DBMS'];
        }
        if (data.subject_breakdown['Computer Networks'] !== undefined) {
            currentProfile.networks_score = data.subject_breakdown['Computer Networks'];
        }
        runPredictPlacement(currentProfile);
    }
}

function displayLocalMCQResults(answers, questions) {
    const keys = {
        1: "Stack",
        2: "O(log n)",
        3: "First Come First Serve (FCFS)",
        4: "Preemption Allowed",
        5: "2NF",
        6: "Isolation",
        7: "Transport Layer",
        8: "443",
        9: "200 meters",
        10: "6 days"
    };

    let correct = 0;
    const details = questions.map(q => {
        const uAns = answers[q.id];
        const cAns = keys[q.id];
        const isCorr = (uAns === cAns);
        if (isCorr) correct++;
        return {
            id: q.id,
            user_answer: uAns,
            correct_answer: cAns,
            is_correct: isCorr
        };
    });

    const scorePct = Math.round((correct / questions.length) * 100);
    displayMCQResults({
        status: 'success',
        total_questions: questions.length,
        correct_count: correct,
        score_percentage: scorePct,
        subject_breakdown: { "Overall CS & Aptitude": scorePct },
        details: details
    });
}
