// Student Performance Analysis Platform Controller

document.addEventListener('DOMContentLoaded', () => {
    // App State
    const state = {
        activeTab: 'dashboard',
        selectedChart: 'grade_distribution',
        students: [],
        currentStudentId: null
    };

    // DOM Elements
    const sidebarMenuItems = document.querySelectorAll('.menu-item');
    const tabPanels = document.querySelectorAll('.tab-panel');
    const currentBreadcrumb = document.getElementById('current-breadcrumb');
    const pageTitle = document.getElementById('page-title');
    const btnSyncData = document.getElementById('btn-refresh-data');

    // Dashboard Upload State Elements
    const dashboardUploadState = document.getElementById('dashboard-upload-state');
    const dashboardAnalyticsState = document.getElementById('dashboard-analytics-state');
    const uploadDropZone = document.getElementById('upload-drop-zone');
    const dashboardUploadInput = document.getElementById('dashboard-upload-input');
    const btnBrowseCsv = document.getElementById('btn-browse-csv');
    const uploadProgressWrapper = document.getElementById('upload-progress-wrapper');
    const uploadProgressBar = document.getElementById('upload-progress-bar');
    const uploadProgressLabel = document.getElementById('upload-progress-label');
    const datasetBadgeLabel = document.getElementById('dataset-badge-label');
    const btnReuploadCsv = document.getElementById('btn-reupload-csv');
    const reuploadInput = document.getElementById('reupload-input');
    const btnClearData = document.getElementById('btn-clear-data');

    // Dashboard Analytics Elements
    const statTotalStudents = document.getElementById('stat-total-students');
    const statClassAverage = document.getElementById('stat-class-average');
    const statTopSubject = document.getElementById('stat-top-subject');
    const statAtRisk = document.getElementById('stat-at-risk');
    const chartSelectors = document.querySelectorAll('.chart-sel-btn');
    const dashboardChartImg = document.getElementById('dashboard-chart-img');

    // Student Record Elements
    const studentsTableBody = document.getElementById('students-table-body');
    const filterSearch = document.getElementById('filter-search');
    const filterGradeLevel = document.getElementById('filter-grade-level');
    const filterRisk = document.getElementById('filter-risk');
    const btnAddStudent = document.getElementById('btn-add-student');
    const btnExportCsv = document.getElementById('btn-export-csv');
    const btnImportCsv = document.getElementById('btn-import-csv');

    // SQL Sandbox Elements
    const sqlQueryInput = document.getElementById('sql-query-input');
    const btnRunQuery = document.getElementById('btn-run-query');
    const sqlStatus = document.getElementById('sql-status');
    const sqlResultContainer = document.getElementById('sql-result-table-container');
    const sqlTemplateBtns = document.querySelectorAll('.sql-template-btn');

    // Grade Predictor Elements
    const sliderMidterm = document.getElementById('predict-midterm');
    const sliderStudy = document.getElementById('predict-study');
    const sliderAttendance = document.getElementById('predict-attendance');
    const valMidterm = document.getElementById('val-predict-midterm');
    const valStudy = document.getElementById('val-predict-study');
    const valAttendance = document.getElementById('val-predict-attendance');
    const predLetter = document.getElementById('pred-letter-grade');
    const predFinal = document.getElementById('pred-final-grade');
    const predDeltaIcon = document.getElementById('pred-delta-icon');
    const predGradeChange = document.getElementById('pred-grade-change');
    const predDeltaWrapper = document.getElementById('pred-delta-wrapper');
    const predRiskCard = document.getElementById('pred-risk-card');
    const predRiskIconWrapper = document.getElementById('pred-risk-icon-wrapper');
    const predRiskTitle = document.getElementById('pred-risk-title');
    const predRiskDesc = document.getElementById('pred-risk-desc');

    // Modals
    const studentModal = document.getElementById('student-modal');
    const btnCloseStudentModal = document.getElementById('btn-close-student-modal');
    const studentForm = document.getElementById('student-form');
    const studentFormId = document.getElementById('student-id-field');
    const studentFormFirstName = document.getElementById('student-first-name');
    const studentFormLastName = document.getElementById('student-last-name');
    const studentFormGender = document.getElementById('student-gender');
    const studentFormGradeLevel = document.getElementById('student-grade-level');
    const studentFormAttendance = document.getElementById('student-attendance');
    const studentFormEnrollment = document.getElementById('student-enrollment');
    const btnCancelStudentForm = document.getElementById('btn-cancel-student-form');

    const reportCardModal = document.getElementById('report-card-modal');
    const btnCloseReportModal = document.getElementById('btn-close-report-modal');
    const reportStudentName = document.getElementById('report-student-name');
    const reportStudentGradeLevel = document.getElementById('report-student-grade-level');
    const reportStudentGender = document.getElementById('report-student-gender');
    const reportStudentAttendance = document.getElementById('report-student-attendance');
    const reportStudentAvgGrade = document.getElementById('report-student-avg-grade');
    const reportStudentEnrollment = document.getElementById('report-student-enrollment');
    const gradesTableBody = document.getElementById('grades-table-body');
    const addGradeForm = document.getElementById('add-grade-form');
    const gradeSubject = document.getElementById('grade-subject');
    const gradeSemester = document.getElementById('grade-semester');
    const gradeStudyHours = document.getElementById('grade-study-hours');
    const gradeMidterm = document.getElementById('grade-midterm');
    const gradeFinal = document.getElementById('grade-final');

    // -------------------------------------------------------------
    // Core Application Initialization
    // -------------------------------------------------------------
    function init() {
        setupTabs();
        setupDashboardUpload();
        checkDataAndUpdateDashboard(); // Decide which state to show
        setupSQLSandbox();
        setupGradePredictor();
        setupModals();

        // Sync Data Event
        btnSyncData.addEventListener('click', async () => {
            btnSyncData.disabled = true;
            btnSyncData.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Syncing...';
            try {
                await fetch('/api/dashboard/charts/generate', { method: 'POST' });
                await checkDataAndUpdateDashboard();
                await loadStudentRecords();
            } catch (err) {
                console.error(err);
                alert('Sync failed. Please check backend connection.');
            } finally {
                btnSyncData.disabled = false;
                btnSyncData.innerHTML = '<i class="fa-solid fa-rotate"></i> Sync Data';
            }
        });
    }

    // -------------------------------------------------------------
    // Dashboard State Management
    // -------------------------------------------------------------
    async function checkDataAndUpdateDashboard() {
        try {
            const res = await fetch('/api/dashboard/stats');
            const data = await res.json();

            if (data.total_students === 0) {
                showUploadState();
            } else {
                showAnalyticsState(data);
                updateChartDisplay();
                loadStudentRecords();
            }
        } catch (err) {
            console.error('Failed to check data state', err);
            showUploadState();
        }
    }

    function showUploadState() {
        dashboardUploadState.style.display = 'block';
        dashboardAnalyticsState.style.display = 'none';
        // Hide upload progress
        uploadProgressWrapper.style.display = 'none';
        uploadDropZone.style.display = 'flex';
    }

    function showAnalyticsState(data) {
        dashboardUploadState.style.display = 'none';
        dashboardAnalyticsState.style.display = 'block';

        statTotalStudents.textContent = data.total_students;
        statClassAverage.textContent = `${data.class_average}%`;
        statTopSubject.textContent = data.top_subject;
        statAtRisk.textContent = data.at_risk_students;
        datasetBadgeLabel.textContent = `${data.total_students} students loaded`;
    }

    async function loadDashboardData() {
        try {
            const res = await fetch('/api/dashboard/stats');
            const data = await res.json();
            if (data.total_students > 0) {
                showAnalyticsState(data);
            }
        } catch (err) {
            console.error('Failed to load stats', err);
        }
    }

    function updateChartDisplay() {
        const timestamp = new Date().getTime();
        dashboardChartImg.src = `/static/charts/${state.selectedChart}.png?t=${timestamp}`;
    }

    chartSelectors.forEach(selector => {
        selector.addEventListener('click', () => {
            chartSelectors.forEach(s => s.classList.remove('active'));
            selector.classList.add('active');
            state.selectedChart = selector.getAttribute('data-chart');
            updateChartDisplay();
        });
    });

    // -------------------------------------------------------------
    // Tab Navigation System
    // -------------------------------------------------------------
    function setupTabs() {
        sidebarMenuItems.forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const targetTab = item.getAttribute('data-tab');

                sidebarMenuItems.forEach(mi => mi.classList.remove('active'));
                item.classList.add('active');

                tabPanels.forEach(panel => panel.classList.remove('active'));
                const targetPanel = document.getElementById(`tab-${targetTab}`);
                if (targetPanel) targetPanel.classList.add('active');

                state.activeTab = targetTab;

                const names = {
                    dashboard: { breadcrumb: 'Dashboard', title: 'Analytics Overview' },
                    students: { breadcrumb: 'Student Records', title: 'Student Performance Directory' },
                    sandbox: { breadcrumb: 'SQL Sandbox', title: 'Interactive SQL Workspace' },
                    predictor: { breadcrumb: 'Grade Predictor', title: 'Predictive Analytics Simulator' }
                };
                currentBreadcrumb.textContent = names[targetTab].breadcrumb;
                pageTitle.textContent = names[targetTab].title;

                if (targetTab === 'dashboard') {
                    checkDataAndUpdateDashboard();
                } else if (targetTab === 'students') {
                    loadStudentRecords();
                }
            });
        });
    }

    // -------------------------------------------------------------
    // Dashboard Upload Logic
    // -------------------------------------------------------------
    function setupDashboardUpload() {
        // Browse button triggers file picker
        btnBrowseCsv.addEventListener('click', () => dashboardUploadInput.click());

        // File picked via file picker
        dashboardUploadInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) handleCsvUpload(file);
            e.target.value = '';
        });

        // Drag & drop onto drop zone
        uploadDropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadDropZone.classList.add('dragover');
        });
        uploadDropZone.addEventListener('dragleave', () => {
            uploadDropZone.classList.remove('dragover');
        });
        uploadDropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadDropZone.classList.remove('dragover');
            const file = e.dataTransfer.files[0];
            if (file && file.name.endsWith('.csv')) {
                handleCsvUpload(file);
            } else {
                showToast('Please drop a valid .csv file.', 'error');
            }
        });

        // Re-upload button (from analytics state)
        btnReuploadCsv.addEventListener('click', () => reuploadInput.click());
        reuploadInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) handleCsvUpload(file, true);
            e.target.value = '';
        });

        // Clear Data button
        btnClearData.addEventListener('click', async () => {
            if (!confirm('This will delete ALL student data from the database. Are you sure?')) return;
            try {
                const res = await fetch('/api/clear', { method: 'DELETE' });
                const result = await res.json();
                if (res.ok) {
                    showToast('All data cleared. Upload a new dataset.', 'success');
                    showUploadState();
                    loadStudentRecords();
                } else {
                    showToast('Error: ' + result.detail, 'error');
                }
            } catch (err) {
                showToast('Clear request failed.', 'error');
            }
        });
    }

    async function handleCsvUpload(file, isReplace = false) {
        // Show progress
        uploadDropZone.style.display = 'none';
        uploadProgressWrapper.style.display = 'flex';
        uploadProgressLabel.textContent = 'Uploading & analysing your dataset...';

        // Animate progress bar (fake progress while waiting for server)
        let progress = 0;
        uploadProgressBar.style.width = '0%';
        const ticker = setInterval(() => {
            progress = Math.min(progress + Math.random() * 12, 85);
            uploadProgressBar.style.width = `${progress}%`;
        }, 200);

        const formData = new FormData();
        formData.append('file', file);

        try {
            const res = await fetch('/api/import', { method: 'POST', body: formData });
            const result = await res.json();

            clearInterval(ticker);
            uploadProgressBar.style.width = '100%';
            uploadProgressLabel.textContent = 'Done! Generating charts...';

            if (res.ok) {
                // Trigger chart generation
                await fetch('/api/dashboard/charts/generate', { method: 'POST' });
                await new Promise(r => setTimeout(r, 400)); // brief visual pause
                await checkDataAndUpdateDashboard();
                showToast(result.message, 'success');
            } else {
                showToast('Import failed: ' + result.detail, 'error');
                showUploadState(); // Return to upload UI
            }
        } catch (err) {
            clearInterval(ticker);
            showToast('Upload error. Check that the server is running.', 'error');
            showUploadState();
        }
    }

    // Simple toast notification
    function showToast(message, type = 'success') {
        const existing = document.getElementById('app-toast');
        if (existing) existing.remove();

        const toast = document.createElement('div');
        toast.id = 'app-toast';
        toast.className = `app-toast app-toast-${type}`;
        toast.innerHTML = `<i class="fa-solid fa-${type === 'success' ? 'circle-check' : 'circle-exclamation'}"></i> ${message}`;
        document.body.appendChild(toast);

        requestAnimationFrame(() => toast.classList.add('show'));
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 400);
        }, 4000);
    }

    // -------------------------------------------------------------
    // Student Database Logic
    // -------------------------------------------------------------
    async function loadStudentRecords() {
        try {
            const search = filterSearch.value;
            const grade = filterGradeLevel.value;
            const risk = filterRisk.checked;
            
            let url = '/api/students?';
            if (search) url += `search=${encodeURIComponent(search)}&`;
            if (grade) url += `grade_level=${encodeURIComponent(grade)}&`;
            if (risk) url += `is_at_risk=true`;
            
            const res = await fetch(url);
            const data = await res.json();
            state.students = data;
            
            renderStudentsTable(data);
        } catch (err) {
            console.error('Failed to load students', err);
        }
    }

    // Event listeners for student filters
    filterSearch.addEventListener('input', debounce(loadStudentRecords, 300));
    filterGradeLevel.addEventListener('change', loadStudentRecords);
    filterRisk.addEventListener('change', loadStudentRecords);

    function renderStudentsTable(students) {
        studentsTableBody.innerHTML = '';
        
        if (students.length === 0) {
            studentsTableBody.innerHTML = `
                <tr>
                    <td colspan="8" class="text-center" style="text-align: center; padding: 40px; color: var(--text-muted);">
                        <i class="fa-solid fa-folder-open" style="font-size: 24px; margin-bottom: 8px; display: block; opacity: 0.5;"></i>
                        No student records match the filters.
                    </td>
                </tr>
            `;
            return;
        }
        
        students.forEach(student => {
            const tr = document.createElement('tr');
            
            // Academic standing badge based on grade average
            let statusBadge = '';
            let isAtRisk = false;
            
            const avg = student.average_grade;
            const att = student.attendance_rate;
            
            if (avg < 60.0 || att < 80.0) {
                statusBadge = '<span class="badge badge-danger">At Risk</span>';
                isAtRisk = true;
            } else if (avg >= 85.0) {
                statusBadge = '<span class="badge badge-success">Outstanding</span>';
            } else if (avg >= 70.0) {
                statusBadge = '<span class="badge badge-primary" style="background-color:rgba(99,102,241,0.15); color:var(--primary); border:1px solid rgba(99,102,241,0.2);">Good</span>';
            } else {
                statusBadge = '<span class="badge badge-warning">Passing</span>';
            }
            
            tr.innerHTML = `
                <td>#${student.id}</td>
                <td class="font-bold">${student.first_name} ${student.last_name}</td>
                <td>${student.gender}</td>
                <td>${student.grade_level}</td>
                <td>
                    <span style="color: ${att < 80.0 ? 'var(--danger)' : 'white'}; font-weight: ${att < 80.0 ? '600' : 'normal'}">
                        ${att}%
                    </span>
                </td>
                <td class="font-bold">${avg > 0 ? avg + '%' : 'N/A'}</td>
                <td>${statusBadge}</td>
                <td class="actions-cell">
                    <button class="btn-icon btn-view" title="View Profile" data-id="${student.id}"><i class="fa-solid fa-address-card"></i></button>
                    <button class="btn-icon btn-edit" title="Edit Student" data-id="${student.id}"><i class="fa-solid fa-pen"></i></button>
                    <button class="btn-icon btn-delete" title="Delete Student" data-id="${student.id}"><i class="fa-solid fa-trash"></i></button>
                </td>
            `;
            
            studentsTableBody.appendChild(tr);
        });

        // Add Event Listeners for actions
        document.querySelectorAll('.btn-view').forEach(btn => {
            btn.addEventListener('click', () => openReportCardModal(btn.getAttribute('data-id')));
        });
        document.querySelectorAll('.btn-edit').forEach(btn => {
            btn.addEventListener('click', () => openStudentModal(btn.getAttribute('data-id')));
        });
        document.querySelectorAll('.btn-delete').forEach(btn => {
            btn.addEventListener('click', () => deleteStudent(btn.getAttribute('data-id')));
        });
    }

    // CRUD - Add Student Button Click
    btnAddStudent.addEventListener('click', () => {
        openStudentModal();
    });

    // CRUD - Delete Student Action
    async function deleteStudent(studentId) {
        if (confirm('Are you sure you want to delete this student and all their academic history? This cannot be undone.')) {
            try {
                const res = await fetch(`/api/students/${studentId}`, { method: 'DELETE' });
                const result = await res.json();
                if (res.ok) {
                    alert(result.message);
                    loadStudentRecords();
                    loadDashboardData();
                } else {
                    alert('Error: ' + result.detail);
                }
            } catch (err) {
                console.error(err);
                alert('Deletion failed.');
            }
        }
    }

    // Export CSV Data
    btnExportCsv.addEventListener('click', () => {
        window.location.href = '/api/export';
    });

    // Import CSV Data
    btnImportCsv.addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('file', file);

        try {
            const res = await fetch('/api/import', {
                method: 'POST',
                body: formData
            });
            const result = await res.json();
            if (res.ok) {
                alert(result.message);
                loadStudentRecords();
                loadDashboardData();
            } else {
                alert('Error importing data: ' + result.detail);
            }
        } catch (err) {
            console.error(err);
            alert('Upload failed.');
        } finally {
            e.target.value = ''; // Reset file input
        }
    });

    // -------------------------------------------------------------
    // SQL Sandbox Logic
    // -------------------------------------------------------------
    function setupSQLSandbox() {
        // Quick templates loader
        sqlTemplateBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const sqlText = btn.getAttribute('data-sql');
                sqlQueryInput.value = sqlText;
            });
        });

        // Query execution
        btnRunQuery.addEventListener('click', async () => {
            const query = sqlQueryInput.value.trim();
            if (!query) {
                alert('Query is empty.');
                return;
            }

            btnRunQuery.disabled = true;
            btnRunQuery.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Executing...';
            sqlStatus.className = 'sql-status-badge text-muted';
            sqlStatus.textContent = 'Running...';

            try {
                const res = await fetch('/api/sql/run', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query: query })
                });
                
                const result = await res.json();
                
                if (res.ok) {
                    sqlStatus.className = 'sql-status-badge success';
                    sqlStatus.textContent = `Success - ${result.row_count} rows returned`;
                    renderSQLResultTable(result.columns, result.rows);
                } else {
                    sqlStatus.className = 'sql-status-badge error';
                    sqlStatus.textContent = 'Syntax Error';
                    renderSQLErrorConsole(result.detail);
                }
            } catch (err) {
                console.error(err);
                sqlStatus.className = 'sql-status-badge error';
                sqlStatus.textContent = 'Execution Failed';
                renderSQLErrorConsole('API Error connecting to database engine. Verify backend logs.');
            } finally {
                btnRunQuery.disabled = false;
                btnRunQuery.innerHTML = '<i class="fa-solid fa-play"></i> Execute Query';
            }
        });
    }

    function renderSQLResultTable(columns, rows) {
        if (rows.length === 0) {
            sqlResultContainer.innerHTML = `
                <div class="empty-state">
                    <i class="fa-solid fa-table-list"></i>
                    <p>Query executed successfully, but returned 0 rows.</p>
                </div>
            `;
            return;
        }

        let html = `<table><thead><tr>`;
        columns.forEach(col => {
            html += `<th>${col}</th>`;
        });
        html += `</tr></thead><tbody>`;
        
        rows.forEach(row => {
            html += `<tr>`;
            columns.forEach(col => {
                const val = row[col];
                html += `<td>${val !== null ? val : '<span style="color:#475569">NULL</span>'}</td>`;
            });
            html += `</tr>`;
        });
        
        html += `</tbody></table>`;
        sqlResultContainer.innerHTML = html;
    }

    function renderSQLErrorConsole(errorMessage) {
        sqlResultContainer.innerHTML = `
            <div class="sql-error-console">
<i class="fa-solid fa-circle-exclamation" style="margin-right:6px"></i> SQLite Engine Error output:
--------------------------------------------------------------------------------
${errorMessage}
            </div>
        `;
    }

    // -------------------------------------------------------------
    // Grade Predictor Logic
    // -------------------------------------------------------------
    function setupGradePredictor() {
        const updatePrediction = debounce(async () => {
            const midterm = parseFloat(sliderMidterm.value);
            const study = parseFloat(sliderStudy.value);
            const attendance = parseFloat(sliderAttendance.value);

            // Update numerical labels in real time
            valMidterm.textContent = `${midterm}%`;
            valStudy.textContent = `${study.toFixed(1)} hrs`;
            valAttendance.textContent = `${attendance}%`;

            try {
                const res = await fetch(`/api/analytics/predict?study_hours=${study}&attendance_rate=${attendance}&midterm_grade=${midterm}`);
                const data = await res.json();

                // Update predictions
                predLetter.textContent = data.letter_grade;
                predFinal.textContent = `${data.predicted_grade}%`;
                
                // Color delta
                const change = data.grade_change;
                predGradeChange.textContent = `${change >= 0 ? '+' : ''}${change}%`;
                
                if (change >= 0) {
                    predDeltaWrapper.className = 'grade-delta-indicator positive';
                    predDeltaIcon.className = 'fa-solid fa-arrow-trend-up';
                } else {
                    predDeltaWrapper.className = 'grade-delta-indicator negative';
                    predDeltaIcon.className = 'fa-solid fa-arrow-trend-down';
                }

                // Color risk card
                if (data.is_at_risk) {
                    predRiskCard.className = 'academic-risk-alert risk-level-high';
                    predRiskIconWrapper.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i>';
                    predRiskTitle.textContent = 'High Academic Risk Detected';
                    predRiskDesc.textContent = 'Simulated grade is failing (< 60%) or attendance rate is below 80%. Early guidance recommended.';
                } else {
                    predRiskCard.className = 'academic-risk-alert risk-level-low';
                    predRiskIconWrapper.innerHTML = '<i class="fa-solid fa-shield-halved"></i>';
                    predRiskTitle.textContent = 'Stable Academic Performance';
                    predRiskDesc.textContent = 'The simulated parameters show stable performance. Student is currently low risk.';
                }
            } catch (err) {
                console.error(err);
            }
        }, 100);

        // Attach event listeners to sliders
        [sliderMidterm, sliderStudy, sliderAttendance].forEach(slider => {
            slider.addEventListener('input', updatePrediction);
        });

        // Trigger initial forecast calculation
        updatePrediction();
    }

    // -------------------------------------------------------------
    // Modals Handlers
    // -------------------------------------------------------------
    function setupModals() {
        // Close buttons clicks
        btnCloseStudentModal.addEventListener('click', () => studentModal.classList.remove('active'));
        btnCancelStudentForm.addEventListener('click', () => studentModal.classList.remove('active'));
        btnCloseReportModal.addEventListener('click', () => reportCardModal.classList.remove('active'));

        // Prevent modal card clicks from bubble-closing
        document.querySelectorAll('.modal-card').forEach(card => {
            card.addEventListener('click', (e) => e.stopPropagation());
        });

        // Overlay backdrop clicks close modals
        document.querySelectorAll('.modal-overlay').forEach(overlay => {
            overlay.addEventListener('click', () => overlay.classList.remove('active'));
        });

        // Save Student Form Submit
        studentForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const isEdit = !!studentFormId.value;
            const studentId = studentFormId.value;

            const payload = {
                first_name: studentFormFirstName.value.trim(),
                last_name: studentFormLastName.value.trim(),
                gender: studentFormGender.value,
                grade_level: studentFormGradeLevel.value,
                attendance_rate: parseFloat(studentFormAttendance.value),
                enrollment_year: parseInt(studentFormEnrollment.value)
            };

            try {
                let res, result;
                if (isEdit) {
                    res = await fetch(`/api/students/${studentId}`, {
                        method: 'PUT',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                    result = await res.json();
                } else {
                    res = await fetch('/api/students', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                    result = await res.json();
                }

                if (res.ok) {
                    alert(result.message);
                    studentModal.classList.remove('active');
                    loadStudentRecords();
                    loadDashboardData();
                } else {
                    alert('Error: ' + result.detail);
                }
            } catch (err) {
                console.error(err);
                alert('Save request failed.');
            }
        });

        // Add Subject Grade Form Submit
        addGradeForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const payload = {
                subject_name: gradeSubject.value.trim(),
                semester: gradeSemester.value,
                study_hours_per_week: parseFloat(gradeStudyHours.value),
                midterm_grade: parseFloat(gradeMidterm.value),
                final_grade: parseFloat(gradeFinal.value)
            };

            try {
                const res = await fetch(`/api/students/${state.currentStudentId}/grades`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                
                const result = await res.json();
                if (res.ok) {
                    alert(result.message);
                    addGradeForm.reset();
                    
                    // Reopen / Reload details modal to show changes
                    openReportCardModal(state.currentStudentId);
                    loadStudentRecords();
                    loadDashboardData();
                } else {
                    alert('Error: ' + result.detail);
                }
            } catch (err) {
                console.error(err);
                alert('Adding grade entry failed.');
            }
        });
    }

    // Modal - Open/Edit student record
    async function openStudentModal(studentId = null) {
        studentForm.reset();
        
        if (studentId) {
            document.getElementById('student-modal-title').textContent = 'Edit Student Details';
            studentFormId.value = studentId;

            // Load current details
            try {
                const res = await fetch(`/api/students/${studentId}`);
                const student = await res.json();
                
                studentFormFirstName.value = student.first_name;
                studentFormLastName.value = student.last_name;
                studentFormGender.value = student.gender;
                studentFormGradeLevel.value = student.grade_level;
                studentFormAttendance.value = student.attendance_rate;
                studentFormEnrollment.value = student.enrollment_year;
            } catch (err) {
                console.error(err);
                alert('Failed to load student details.');
                return;
            }
        } else {
            document.getElementById('student-modal-title').textContent = 'Register New Student';
            studentFormId.value = '';
            studentFormEnrollment.value = new Date().getFullYear();
        }

        studentModal.classList.add('active');
    }

    // Modal - View Student Profile & Report Card
    async function openReportCardModal(studentId) {
        state.currentStudentId = studentId;
        addGradeForm.reset();

        try {
            const res = await fetch(`/api/students/${studentId}`);
            if (!res.ok) {
                alert('Student profile not found.');
                return;
            }
            const student = await res.json();

            // Populate profile headers
            reportStudentName.textContent = `${student.first_name} ${student.last_name}`;
            reportStudentGradeLevel.textContent = student.grade_level;
            reportStudentGender.textContent = student.gender;
            reportStudentAttendance.textContent = `${student.attendance_rate}%`;
            reportStudentEnrollment.textContent = student.enrollment_year;
            
            // Set average grade with color warning if failing
            reportStudentAvgGrade.textContent = `${student.average_grade}%`;
            if (student.average_grade < 60.0 || student.attendance_rate < 80.0) {
                reportStudentAvgGrade.className = 'text-primary font-bold';
                reportStudentAvgGrade.style.color = 'var(--danger)';
            } else {
                reportStudentAvgGrade.className = 'text-primary font-bold';
                reportStudentAvgGrade.style.color = 'var(--primary)';
            }

            // Populate grades list table
            gradesTableBody.innerHTML = '';
            
            if (student.grades.length === 0) {
                gradesTableBody.innerHTML = `
                    <tr>
                        <td colspan="5" style="text-align: center; color: var(--text-muted); padding: 20px;">
                            No course records found for this student. Use form below to record grades.
                        </td>
                    </tr>
                `;
            } else {
                student.grades.forEach(grade => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td class="font-bold">${grade.subject_name}</td>
                        <td>${grade.semester}</td>
                        <td>${grade.study_hours_per_week} hrs/wk</td>
                        <td>${grade.midterm_grade}%</td>
                        <td class="font-bold" style="color: ${grade.final_grade < 60.0 ? 'var(--danger)' : 'white'}">
                            ${grade.final_grade}%
                        </td>
                    `;
                    gradesTableBody.appendChild(tr);
                });
            }

            reportCardModal.classList.add('active');

        } catch (err) {
            console.error(err);
            alert('Failed to load profile report.');
        }
    }

    // -------------------------------------------------------------
    // Helper Utilities
    // -------------------------------------------------------------
    function debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    // Launch!
    init();
});
