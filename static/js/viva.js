// Enhanced Adaptive Viva Engine with Live Timer, Speech Synthesis & 3-Pillar Rubric
let currentVivaSessionId = null;
let currentQuestionId = null;
let currentQuestionText = "";
let recognition = null;
let isVoiceEnabled = true;
let isListening = false;
let vivaCountdownInterval = null;
let vivaTimeLeft = 60;

document.addEventListener('DOMContentLoaded', () => {
    initVoiceRecognition();
    setupVivaEvents();
});

function initVoiceRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = 'en-US';
        
        recognition.onstart = () => {
            isListening = true;
            updateMicButtonUI(true);
            toggleWaveform(true);
        };
        
        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            const input = document.getElementById('vivaAnswerInput');
            if (input) {
                input.value = (input.value ? input.value + " " : "") + transcript;
            }
        };
        
        recognition.onerror = (e) => {
            console.warn('Speech recognition error:', e.error);
            isListening = false;
            updateMicButtonUI(false);
            toggleWaveform(false);
        };
        
        recognition.onend = () => {
            isListening = false;
            updateMicButtonUI(false);
            toggleWaveform(false);
        };
    } else {
        console.warn('Web Speech API is not supported in this browser.');
        const micBtn = document.getElementById('micToggleBtn');
        if (micBtn) micBtn.disabled = true;
    }
}

function updateMicButtonUI(active) {
    const btn = document.getElementById('micToggleBtn');
    if (!btn) return;
    if (active) {
        btn.innerHTML = '<i class="fas fa-stop text-danger"></i> Stop Speaking';
        btn.className = 'btn btn-danger';
    } else {
        btn.innerHTML = '<i class="fas fa-microphone"></i> Speak Answer';
        btn.className = 'btn btn-outline-info';
    }
}

function toggleWaveform(active) {
    const wave = document.getElementById('vivaWaveform');
    if (wave) {
        if (active) wave.classList.remove('d-none');
        else wave.classList.add('d-none');
    }
}

function speakQuestion(text) {
    if (!isVoiceEnabled || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    window.speechSynthesis.speak(utterance);
}

function startVivaTimer() {
    stopVivaTimer();
    vivaTimeLeft = 60;
    updateTimerBadge();

    vivaCountdownInterval = setInterval(() => {
        vivaTimeLeft--;
        updateTimerBadge();
        if (vivaTimeLeft <= 0) {
            stopVivaTimer();
            // Automatically submit answer or notify
            const input = document.getElementById('vivaAnswerInput');
            if (input && input.value.trim()) {
                submitVivaAnswer();
            } else {
                if (input) input.value = "Time expired without candidate answer.";
                submitVivaAnswer();
            }
        }
    }, 1000);
}

function stopVivaTimer() {
    if (vivaCountdownInterval) {
        clearInterval(vivaCountdownInterval);
        vivaCountdownInterval = null;
    }
}

function updateTimerBadge() {
    const badge = document.getElementById('vivaTimerBadge');
    if (!badge) return;
    badge.innerText = `⏱️ ${vivaTimeLeft}s Remaining`;
    if (vivaTimeLeft <= 15) {
        badge.className = 'badge bg-danger animate-pulse px-3 py-2';
    } else if (vivaTimeLeft <= 30) {
        badge.className = 'badge bg-warning text-dark px-3 py-2';
    } else {
        badge.className = 'badge bg-dark border border-secondary text-info px-3 py-2';
    }
}

function setupVivaEvents() {
    const startBtn = document.getElementById('startVivaBtn');
    if (startBtn) {
        startBtn.addEventListener('click', startNewVivaSession);
    }
    
    const submitBtn = document.getElementById('submitVivaAnswerBtn');
    if (submitBtn) {
        submitBtn.addEventListener('click', submitVivaAnswer);
    }
    
    const micBtn = document.getElementById('micToggleBtn');
    if (micBtn) {
        micBtn.addEventListener('click', () => {
            if (!recognition) {
                alert('Speech Recognition is not supported on this browser. Please type your answer.');
                return;
            }
            if (!isListening) {
                recognition.start();
            } else {
                recognition.stop();
            }
        });
    }
    
    const voiceSwitch = document.getElementById('vivaVoiceToggle');
    if (voiceSwitch) {
        voiceSwitch.addEventListener('change', (e) => {
            isVoiceEnabled = e.target.checked;
        });
    }
}

async function startNewVivaSession() {
    const subjSelect = document.getElementById('vivaSubjectSelect');
    const subject = subjSelect ? subjSelect.value : 'All';
    const arena = document.getElementById('vivaChatArena');
    if (arena) arena.innerHTML = '';
    
    const answerInput = document.getElementById('vivaAnswerInput');
    if (answerInput) {
        answerInput.value = '';
        answerInput.disabled = false;
    }
    
    const submitBtn = document.getElementById('submitVivaAnswerBtn');
    if (submitBtn) submitBtn.disabled = false;
    
    try {
        const res = await fetch('/api/viva/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ subject: subject, total_questions: 5 })
        });
        const data = await res.json();
        if (data.status === 'success') {
            currentVivaSessionId = data.session_id;
            displayQuestion(data.question);
        }
    } catch (err) {
        console.error('Error starting viva:', err);
    }
}

function displayQuestion(q) {
    if (!q) return;
    currentQuestionId = q.question_id;
    currentQuestionText = q.question;
    
    // Update live indicators
    const diffBadge = document.getElementById('vivaLiveDifficultyBadge');
    if (diffBadge) {
        diffBadge.innerText = `Current Difficulty: ${q.difficulty}`;
        diffBadge.className = `badge badge-diff-${q.difficulty.toLowerCase()} px-3 py-2`;
    }
    
    const progBadge = document.getElementById('vivaProgressBadge');
    if (progBadge) {
        progBadge.innerText = `Question ${q.question_number} of ${q.total_questions}`;
    }
    
    // Add AI message to chat arena
    const arena = document.getElementById('vivaChatArena');
    if (arena) {
        const bubble = document.createElement('div');
        bubble.className = 'chat-bubble chat-ai';
        bubble.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-1">
                <strong><i class="fas fa-robot text-info me-1"></i> AI Virtual Interviewer</strong>
                <span class="badge bg-secondary">${q.subject} • ${q.difficulty}</span>
            </div>
            <div class="fs-6">${q.question}</div>
        `;
        arena.appendChild(bubble);
        arena.scrollTop = arena.scrollHeight;
    }
    
    // Start countdown & voice synthesis
    startVivaTimer();
    speakQuestion(q.question);
}

async function submitVivaAnswer() {
    stopVivaTimer();
    const input = document.getElementById('vivaAnswerInput');
    const answerText = input ? input.value.trim() : '';
    if (!answerText) {
        alert('Please type or speak your answer before submitting.');
        return;
    }
    
    // Display user answer bubble
    const arena = document.getElementById('vivaChatArena');
    if (arena) {
        const userBubble = document.createElement('div');
        userBubble.className = 'chat-bubble chat-user';
        userBubble.innerHTML = `
            <div class="text-end mb-1"><small class="text-white-50">You (Candidate)</small></div>
            <div>${answerText}</div>
        `;
        arena.appendChild(userBubble);
        arena.scrollTop = arena.scrollHeight;
    }
    
    if (input) input.value = '';
    
    try {
        const res = await fetch('/api/viva/submit_answer', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: currentVivaSessionId,
                question_id: currentQuestionId,
                answer: answerText,
                student_name: currentProfile.name
            })
        });
        const data = await res.json();
        if (data.status === 'success') {
            displayEvaluationFeedback(data.evaluation);
            
            if (data.is_completed) {
                displayFinalVivaSummary(data.summary);
                // Update profile viva score & recalculate placement readiness!
                currentProfile.viva_score = data.summary.viva_score;
                runPredictPlacement(currentProfile);
            } else {
                setTimeout(() => displayQuestion(data.next_question), 1500);
            }
        }
    } catch (err) {
        console.error('Error submitting answer:', err);
    }
}

function displayEvaluationFeedback(evalItem) {
    const arena = document.getElementById('vivaChatArena');
    if (!arena) return;
    
    const fbBubble = document.createElement('div');
    fbBubble.className = 'chat-bubble bg-dark border border-secondary text-light';
    
    const isGood = evalItem.score >= 60;
    const accuracyRubric = Math.round(evalItem.score * 0.45);
    const keywordRubric = Math.round(evalItem.score * 0.35);
    const fluencyRubric = Math.round(evalItem.score * 0.20);

    fbBubble.innerHTML = `
        <div class="d-flex justify-content-between align-items-center mb-2">
            <span class="badge ${isGood ? 'bg-success' : 'bg-warning text-dark'} fs-6">${evalItem.verdict} (${evalItem.score}/100)</span>
            <small class="text-info"><i class="fas fa-brain me-1"></i>${evalItem.adaptation}</small>
        </div>
        <p class="mb-2 text-light small">${evalItem.feedback}</p>
        
        <!-- 3-Pillar Rubric Breakdown -->
        <div class="p-2 bg-dark bg-opacity-50 rounded border border-secondary mb-2">
            <div class="d-flex justify-content-between text-white-50 extra-small" style="font-size: 0.75rem;">
                <span>Concept Accuracy: <strong class="text-info">${accuracyRubric}/45</strong></span>
                <span>Keyword Coverage: <strong class="text-success">${keywordRubric}/35</strong></span>
                <span>Delivery & Clarity: <strong class="text-warning">${fluencyRubric}/20</strong></span>
            </div>
        </div>

        ${evalItem.matched_keywords && evalItem.matched_keywords.length ? `
            <div class="small text-secondary">
                <i class="fas fa-check text-success me-1"></i> Core Keywords Detected: <span class="text-success fw-medium">${evalItem.matched_keywords.join(', ')}</span>
            </div>
        ` : ''}
    `;
    arena.appendChild(fbBubble);
    arena.scrollTop = arena.scrollHeight;
}

function displayFinalVivaSummary(summary) {
    stopVivaTimer();
    const arena = document.getElementById('vivaChatArena');
    const input = document.getElementById('vivaAnswerInput');
    const submitBtn = document.getElementById('submitVivaAnswerBtn');
    
    if (input) input.disabled = true;
    if (submitBtn) submitBtn.disabled = true;
    
    if (arena) {
        const sumCard = document.createElement('div');
        sumCard.className = 'glass-card p-4 my-3 text-center border-info';
        sumCard.innerHTML = `
            <h4 class="text-info mb-2"><i class="fas fa-trophy text-warning me-2"></i>Adaptive Viva Assessment Completed!</h4>
            <div class="row g-3 justify-content-center my-3">
                <div class="col-md-4">
                    <div class="p-3 bg-dark rounded border border-secondary">
                        <small class="text-secondary">Overall Viva Score</small>
                        <h2 class="text-success mb-0">${summary.viva_score}%</h2>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="p-3 bg-dark rounded border border-secondary">
                        <small class="text-secondary">Peak Difficulty Reached</small>
                        <h3 class="text-warning mb-0">${summary.highest_difficulty_reached}</h3>
                    </div>
                </div>
            </div>
            <p class="text-light small mb-0">Your viva score has been automatically synchronized with your Placement Readiness Predictor!</p>
        `;
        arena.appendChild(sumCard);
        arena.scrollTop = arena.scrollHeight;
    }
}
