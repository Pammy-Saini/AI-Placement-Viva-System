// AI Resume ATS Scanner JavaScript with File Upload & Text Analysis
document.addEventListener('DOMContentLoaded', () => {
    const scanBtn = document.getElementById('scanResumeBtn');
    const fileInput = document.getElementById('resumeFileInput');
    const dropzone = document.getElementById('resumeDropzone');
    const fileInfo = document.getElementById('fileSelectedInfo');
    const fileNameSpan = document.getElementById('selectedFileName');
    const clearFileBtn = document.getElementById('clearFileBtn');
    const fileTypeIcon = document.getElementById('fileTypeIcon');
    const textInput = document.getElementById('resumeTextInput');
    const roleSelect = document.getElementById('resumeRoleSelect');
    const loadingIndicator = document.getElementById('atsLoadingIndicator');
    const resultsCard = document.getElementById('atsResultsCard');
    
    let selectedFile = null;

    if (dropzone && fileInput) {
        // Trigger file picker on dropzone click
        dropzone.addEventListener('click', () => fileInput.click());

        // Drag & drop listeners
        ['dragenter', 'dragover'].forEach(eventName => {
            dropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropzone.style.borderColor = '#00ffcc';
                dropzone.style.background = 'rgba(0, 255, 204, 0.1)';
            });
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropzone.style.borderColor = '#3b82f6';
                dropzone.style.background = 'rgba(59, 130, 246, 0.05)';
            });
        });

        dropzone.addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            if (files && files.length > 0) {
                handleFileChosen(files[0]);
            }
        });

        fileInput.addEventListener('change', () => {
            if (fileInput.files && fileInput.files.length > 0) {
                handleFileChosen(fileInput.files[0]);
            }
        });
    }

    if (clearFileBtn) {
        clearFileBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            selectedFile = null;
            if (fileInput) fileInput.value = '';
            if (fileInfo) fileInfo.classList.add('d-none');
        });
    }

    function handleFileChosen(file) {
        selectedFile = file;
        if (fileNameSpan) fileNameSpan.innerText = `${file.name} (${Math.round(file.size / 1024)} KB)`;
        if (fileInfo) fileInfo.classList.remove('d-none');

        // Set icon according to extension
        const ext = file.name.split('.').pop().toLowerCase();
        if (fileTypeIcon) {
            if (ext === 'pdf') {
                fileTypeIcon.className = 'fas fa-file-pdf text-danger me-2';
            } else if (ext === 'docx') {
                fileTypeIcon.className = 'fas fa-file-word text-primary me-2';
            } else {
                fileTypeIcon.className = 'fas fa-file-alt text-info me-2';
            }
        }
    }

    function showAtsWarning(msg) {
        let warnBox = document.getElementById('atsInlineWarning');
        if (!warnBox && resultsCard && resultsCard.parentNode) {
            warnBox = document.createElement('div');
            warnBox.id = 'atsInlineWarning';
            warnBox.className = 'alert alert-warning border-warning text-dark mt-3';
            resultsCard.parentNode.insertBefore(warnBox, resultsCard);
        }
        if (warnBox) {
            warnBox.classList.remove('d-none');
            warnBox.innerHTML = `
                <div class="d-flex justify-content-between align-items-start gap-3">
                    <div>
                        <h6 class="fw-bold mb-1"><i class="fas fa-exclamation-triangle me-2"></i>Could Not Read File Text</h6>
                        <p class="small mb-2">${msg}</p>
                        <button type="button" class="btn btn-sm btn-dark" id="fillSampleAtsBtn">
                            <i class="fas fa-magic me-1"></i> Paste Sample Resume Text &amp; Test
                        </button>
                    </div>
                    <button type="button" class="btn-close" aria-label="Close" onclick="document.getElementById('atsInlineWarning').classList.add('d-none')"></button>
                </div>
            `;
            const sampleBtn = document.getElementById('fillSampleAtsBtn');
            if (sampleBtn && textInput) {
                sampleBtn.addEventListener('click', () => {
                    textInput.value = "Full-Stack Developer & B.Tech CSE Student. Skills: JavaScript, HTML, CSS, React, Node.js, Express, MongoDB, SQL, Git, REST API, Python, Docker, TypeScript, Tailwind. Projects: CareerAI Placement Readiness Portal, Real-time Chat App improving API latency by 35%.";
                    warnBox.classList.add('d-none');
                    selectedFile = null;
                    if (fileInput) fileInput.value = '';
                    if (fileInfo) fileInfo.classList.add('d-none');
                    scanBtn.click();
                });
            }
        } else {
            alert('ATS Analysis notice: ' + msg);
        }
        if (textInput) textInput.focus();
    }

    function hideAtsWarning() {
        const warnBox = document.getElementById('atsInlineWarning');
        if (warnBox) warnBox.classList.add('d-none');
    }

    if (scanBtn) {
        scanBtn.addEventListener('click', async () => {
            const role = roleSelect ? roleSelect.value : 'software_engineer';
            const pastedText = textInput ? textInput.value.trim() : '';

            if (!selectedFile && !pastedText) {
                showAtsWarning('Please upload a resume file (PDF, DOCX, TXT) or paste your resume text in Option 2.');
                return;
            }

            // Show loading
            hideAtsWarning();
            if (loadingIndicator) loadingIndicator.classList.remove('d-none');
            if (resultsCard) resultsCard.classList.add('d-none');

            try {
                let data = null;
                if (selectedFile) {
                    // Upload file via FormData
                    const formData = new FormData();
                    formData.append('resume_file', selectedFile);
                    formData.append('target_role', role);

                    const res = await fetch('/api/ats/upload', {
                        method: 'POST',
                        body: formData
                    });
                    data = await res.json();

                    // If file failed (e.g. image-only PDF) and user pasted text in Option 2, fallback seamlessly
                    if (data.status !== 'success' && pastedText) {
                        const textRes = await fetch('/api/ats/analyze', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ resume_text: pastedText, target_role: role })
                        });
                        data = await textRes.json();
                    } else if (data.status === 'success' && data.extracted_text_preview && textInput && !textInput.value) {
                        textInput.value = data.extracted_text_preview;
                    }
                } else {
                    // Analyze pasted text via JSON
                    const res = await fetch('/api/ats/analyze', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ resume_text: pastedText, target_role: role })
                    });
                    data = await res.json();
                }

                if (data.status === 'success') {
                    renderAtsResults(data.analysis);
                } else {
                    showAtsWarning(data.message || 'Unable to parse uploaded resume.');
                }
            } catch (err) {
                console.error('Error scanning resume:', err);
                showAtsWarning('Server error while analyzing resume. Please verify the backend server is running.');
            } finally {
                if (loadingIndicator) loadingIndicator.classList.add('d-none');
            }
        });
    }

    function renderAtsResults(a) {
        if (!resultsCard) return;
        resultsCard.classList.remove('d-none');

        const scoreEl = document.getElementById('atsScoreText');
        if (scoreEl) scoreEl.innerText = `${a.ats_score}%`;

        const roleText = document.getElementById('atsRoleBenchmarkText');
        if (roleText) roleText.innerText = `Target Benchmark: ${a.role_title}`;

        const statusBadge = document.getElementById('atsStatusBadge');
        if (statusBadge) {
            statusBadge.innerText = a.status;
            statusBadge.className = `badge bg-${a.badge} fs-6 px-3 py-2`;
        }

        // Matched skills
        const matchedDiv = document.getElementById('atsMatchedSkills');
        if (matchedDiv) {
            const essHtml = a.matched_essential.map(s => `
                <span class="badge bg-success bg-opacity-25 border border-success text-success m-1 p-2">
                    <i class="fas fa-check me-1"></i>${s}
                </span>
            `).join('');
            const bonHtml = a.matched_bonus.map(s => `
                <span class="badge bg-info bg-opacity-25 border border-info text-info m-1 p-2">
                    <i class="fas fa-plus me-1"></i>${s} (Bonus)
                </span>
            `).join('');
            matchedDiv.innerHTML = (essHtml + bonHtml) || '<span class="text-white-50 small">No matching role keywords detected.</span>';
        }

        // Missing essential skills
        const missingDiv = document.getElementById('atsMissingSkills');
        if (missingDiv) {
            missingDiv.innerHTML = a.missing_essential.length ? a.missing_essential.map(s => `
                <span class="badge bg-danger bg-opacity-25 border border-danger text-danger m-1 p-2">
                    <i class="fas fa-times me-1"></i>${s}
                </span>
            `).join('') : '<span class="text-success small fw-medium"><i class="fas fa-check-double me-1"></i>Great! No critical core skills missing.</span>';
        }

        // Recommendations
        const recsDiv = document.getElementById('atsRecommendations');
        if (recsDiv) {
            recsDiv.innerHTML = a.recommendations.map(r => `
                <li class="text-light small mb-2"><i class="fas fa-arrow-right text-info me-2"></i>${r}</li>
            `).join('');
        }

        // Smooth scroll to results
        resultsCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
});
