// DSA Coding Sandbox & Interactive Test Runner
document.addEventListener('DOMContentLoaded', () => {
    let currentProblems = [];
    let selectedProblem = null;

    const problemListDiv = document.getElementById('problemListContainer');
    const problemTitle = document.getElementById('problemTitle');
    const problemCategory = document.getElementById('problemCategory');
    const problemDifficulty = document.getElementById('problemDifficulty');
    const problemDesc = document.getElementById('problemDescription');
    const codeEditor = document.getElementById('codeEditorInput');
    const runBtn = document.getElementById('runCodeBtn');
    const resetBtn = document.getElementById('resetCodeBtn');
    const resultsContainer = document.getElementById('codeResultsContainer');
    const resultsSummary = document.getElementById('codeResultsSummary');
    const testCasesTbody = document.getElementById('testCasesTbody');
    const codeRunningSpinner = document.getElementById('codeRunningSpinner');

    // Load Problems on init
    loadCodingProblems();

    async function loadCodingProblems() {
        try {
            const res = await fetch('/api/code/problems');
            const data = await res.json();
            if (data.status === 'success' && data.problems.length > 0) {
                currentProblems = data.problems;
                renderProblemButtons(currentProblems);
                selectProblem(currentProblems[0]);
            }
        } catch (err) {
            console.error('Error loading coding problems:', err);
        }
    }

    function renderProblemButtons(problems) {
        if (!problemListDiv) return;
        problemListDiv.innerHTML = problems.map((p, idx) => `
            <button type="button" class="btn btn-outline-info btn-sm text-start mb-2 w-100 ${idx === 0 ? 'active' : ''}" data-id="${p.id}">
                <div class="d-flex justify-content-between align-items-center">
                    <span class="fw-medium text-truncate">${p.title}</span>
                    <span class="badge bg-${p.badge} ms-2">${p.difficulty}</span>
                </div>
            </button>
        `).join('');

        problemListDiv.querySelectorAll('button').forEach(btn => {
            btn.addEventListener('click', () => {
                problemListDiv.querySelectorAll('button').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                const p = currentProblems.find(item => item.id === btn.dataset.id);
                if (p) selectProblem(p);
            });
        });
    }

    function selectProblem(p) {
        selectedProblem = p;
        if (problemTitle) problemTitle.innerText = p.title;
        if (problemCategory) problemCategory.innerText = p.category;
        if (problemDifficulty) {
            problemDifficulty.innerText = p.difficulty;
            problemDifficulty.className = `badge bg-${p.badge}`;
        }
        if (problemDesc) problemDesc.innerText = p.description;
        if (codeEditor) codeEditor.value = p.starter_code;
        if (resultsContainer) resultsContainer.classList.add('d-none');
    }

    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            if (selectedProblem && codeEditor) {
                codeEditor.value = selectedProblem.starter_code;
                if (resultsContainer) resultsContainer.classList.add('d-none');
            }
        });
    }

    if (runBtn) {
        runBtn.addEventListener('click', async () => {
            if (!selectedProblem || !codeEditor) return;
            const code = codeEditor.value;

            if (runBtn) runBtn.disabled = true;
            if (codeRunningSpinner) codeRunningSpinner.classList.remove('d-none');
            if (resultsContainer) resultsContainer.classList.add('d-none');

            try {
                const res = await fetch('/api/code/run', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        problem_id: selectedProblem.id,
                        code: code
                    })
                });
                const data = await res.json();
                renderExecutionResults(data);
            } catch (err) {
                console.error('Error running code:', err);
                alert('Execution error: ' + err.message);
            } finally {
                if (runBtn) runBtn.disabled = false;
                if (codeRunningSpinner) codeRunningSpinner.classList.add('d-none');
            }
        });
    }

    function renderExecutionResults(res) {
        if (!resultsContainer) return;
        resultsContainer.classList.remove('d-none');

        if (res.status === 'syntax_error') {
            if (resultsSummary) {
                resultsSummary.className = 'alert alert-danger py-2 mb-3';
                resultsSummary.innerHTML = `<strong><i class="fas fa-bug me-1"></i>${res.message}</strong><pre class="mb-0 mt-2 text-danger small">${res.traceback || ''}</pre>`;
            }
            if (testCasesTbody) testCasesTbody.innerHTML = '';
            return;
        }

        if (res.status === 'error') {
            if (resultsSummary) {
                resultsSummary.className = 'alert alert-warning py-2 mb-3';
                resultsSummary.innerHTML = `<strong><i class="fas fa-exclamation-circle me-1"></i>${res.message}</strong>`;
            }
            if (testCasesTbody) testCasesTbody.innerHTML = '';
            return;
        }

        // Summary banner
        if (resultsSummary) {
            if (res.all_passed) {
                resultsSummary.className = 'alert alert-success py-2 mb-3';
                resultsSummary.innerHTML = `<strong><i class="fas fa-check-circle me-1"></i>All Test Cases Passed (${res.passed_count}/${res.total_count})!</strong> Execution Time: ${res.execution_time_ms} ms`;
            } else {
                resultsSummary.className = 'alert alert-warning py-2 mb-3';
                resultsSummary.innerHTML = `<strong><i class="fas fa-times-circle me-1"></i>Failed Some Test Cases (${res.passed_count}/${res.total_count} Passed)</strong> Execution Time: ${res.execution_time_ms} ms`;
            }
        }

        // Detailed rows
        if (testCasesTbody && res.test_results) {
            testCasesTbody.innerHTML = res.test_results.map(t => `
                <tr class="${t.passed ? 'table-success bg-opacity-10' : 'table-danger bg-opacity-10'}">
                    <td><code>Test ${t.test_num}</code></td>
                    <td><code>${escapeHtml(t.input)}</code></td>
                    <td><code>${escapeHtml(t.expected)}</code></td>
                    <td><code>${escapeHtml(t.actual)}</code></td>
                    <td>
                        <span class="badge ${t.passed ? 'bg-success' : 'bg-danger'}">
                            ${t.passed ? 'PASSED' : 'FAILED'}
                        </span>
                    </td>
                </tr>
            `).join('');
        }

        resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function escapeHtml(str) {
        if (!str) return '';
        return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }
});
