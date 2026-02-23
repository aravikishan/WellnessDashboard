/* ============================================================
   WellnessDashboard - SPA Application (Vanilla JS)
   ============================================================ */

(function () {
    'use strict';

    /* ========== State ========== */
    const AppState = {
        currentView: 'dashboard',
        userId: null,
        user: null,
        dashboardData: null,
        metrics: [],
        goals: [],
        trends: null,
        loading: false,
    };

    const API_BASE = '/api';

    /* ========== API Client ========== */
    const api = {
        async get(url) {
            const res = await fetch(`${API_BASE}${url}`);
            if (!res.ok) throw new Error(`GET ${url} failed: ${res.status}`);
            return res.json();
        },
        async post(url, body) {
            const res = await fetch(`${API_BASE}${url}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            if (!res.ok) {
                const err = await res.json().catch(() => ({}));
                throw new Error(err.detail || `POST ${url} failed: ${res.status}`);
            }
            return res.json();
        },
        async put(url, body) {
            const res = await fetch(`${API_BASE}${url}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            if (!res.ok) throw new Error(`PUT ${url} failed: ${res.status}`);
            return res.json();
        },
        async del(url) {
            const res = await fetch(`${API_BASE}${url}`, { method: 'DELETE' });
            if (!res.ok) throw new Error(`DELETE ${url} failed: ${res.status}`);
            return res.json();
        },
    };

    /* ========== Toast ========== */
    function showToast(message, type = 'info') {
        let container = document.querySelector('.toast-container');
        if (!container) {
            container = document.createElement('div');
            container.className = 'toast-container';
            document.body.appendChild(container);
        }
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        container.appendChild(toast);
        setTimeout(() => toast.remove(), 3500);
    }

    /* ========== Router ========== */
    function navigate(view) {
        AppState.currentView = view;
        window.location.hash = `#/${view}`;
        renderApp();
    }

    function handleHashChange() {
        const hash = window.location.hash.replace('#/', '') || 'dashboard';
        AppState.currentView = hash;
        renderApp();
    }

    /* ========== Score Color ========== */
    function scoreColor(score) {
        if (score >= 80) return '#27AE60';
        if (score >= 60) return '#F39C12';
        if (score >= 40) return '#E67E22';
        return '#E74C3C';
    }

    /* ========== Gauge SVG ========== */
    function renderGauge(score) {
        const r = 85;
        const circumference = 2 * Math.PI * r;
        const offset = circumference - (score / 100) * circumference;
        const color = scoreColor(score);
        return `
            <div class="score-gauge">
                <svg viewBox="0 0 200 200">
                    <circle class="track" cx="100" cy="100" r="${r}"/>
                    <circle class="progress" cx="100" cy="100" r="${r}"
                        stroke="${color}"
                        stroke-dasharray="${circumference}"
                        stroke-dashoffset="${offset}"/>
                </svg>
                <div class="score-text">
                    <div class="score-number" style="color:${color}">${Math.round(score)}</div>
                    <div class="score-label">Wellness Score</div>
                </div>
            </div>`;
    }

    /* ========== Completion Ring ========== */
    function renderRing(pct, color = '#4A90D9', size = 64) {
        const r = (size / 2) - 6;
        const c = 2 * Math.PI * r;
        const off = c - (Math.min(pct, 100) / 100) * c;
        return `
            <div class="completion-ring" style="width:${size}px;height:${size}px">
                <svg viewBox="0 0 ${size} ${size}" style="width:${size}px;height:${size}px">
                    <circle class="ring-track" cx="${size/2}" cy="${size/2}" r="${r}"/>
                    <circle class="ring-fill" cx="${size/2}" cy="${size/2}" r="${r}"
                        stroke="${color}"
                        stroke-dasharray="${c}"
                        stroke-dashoffset="${off}"/>
                </svg>
                <div class="ring-text" style="color:${color}">${Math.round(pct)}%</div>
            </div>`;
    }

    /* ========== Mini Line Chart (Canvas) ========== */
    function drawLineChart(canvasId, labels, datasets) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        const w = canvas.width = canvas.offsetWidth;
        const h = canvas.height = canvas.offsetHeight || 250;
        ctx.clearRect(0, 0, w, h);

        if (!datasets || datasets.length === 0 || labels.length === 0) return;

        const padding = { top: 20, right: 20, bottom: 40, left: 50 };
        const chartW = w - padding.left - padding.right;
        const chartH = h - padding.top - padding.bottom;

        // Find global min/max
        let allVals = [];
        datasets.forEach(ds => { allVals = allVals.concat(ds.data.filter(v => v !== null && v !== undefined)); });
        if (allVals.length === 0) return;
        let minVal = Math.min(...allVals);
        let maxVal = Math.max(...allVals);
        if (minVal === maxVal) { minVal -= 1; maxVal += 1; }
        const range = maxVal - minVal;

        // Grid lines
        ctx.strokeStyle = '#E1E8ED';
        ctx.lineWidth = 1;
        ctx.font = '11px Segoe UI, sans-serif';
        ctx.fillStyle = '#7F8C8D';
        const gridLines = 5;
        for (let i = 0; i <= gridLines; i++) {
            const y = padding.top + (chartH / gridLines) * i;
            ctx.beginPath();
            ctx.moveTo(padding.left, y);
            ctx.lineTo(w - padding.right, y);
            ctx.stroke();
            const val = maxVal - (range / gridLines) * i;
            ctx.fillText(Math.round(val), 5, y + 4);
        }

        // X-axis labels (show ~7)
        const step = Math.max(1, Math.floor(labels.length / 7));
        ctx.textAlign = 'center';
        labels.forEach((lbl, i) => {
            if (i % step === 0 || i === labels.length - 1) {
                const x = padding.left + (chartW / (labels.length - 1 || 1)) * i;
                ctx.fillText(lbl.slice(5), x, h - 8); // show MM-DD
            }
        });

        // Draw lines
        const colors = ['#4A90D9', '#27AE60', '#F39C12', '#E74C3C', '#9B59B6', '#1ABC9C', '#E67E22'];
        datasets.forEach((ds, di) => {
            ctx.strokeStyle = colors[di % colors.length];
            ctx.lineWidth = 2;
            ctx.beginPath();
            let started = false;
            ds.data.forEach((val, i) => {
                if (val === null || val === undefined) return;
                const x = padding.left + (chartW / (labels.length - 1 || 1)) * i;
                const y = padding.top + chartH - ((val - minVal) / range) * chartH;
                if (!started) { ctx.moveTo(x, y); started = true; }
                else { ctx.lineTo(x, y); }
            });
            ctx.stroke();

            // Dots
            ctx.fillStyle = colors[di % colors.length];
            ds.data.forEach((val, i) => {
                if (val === null || val === undefined) return;
                const x = padding.left + (chartW / (labels.length - 1 || 1)) * i;
                const y = padding.top + chartH - ((val - minVal) / range) * chartH;
                ctx.beginPath();
                ctx.arc(x, y, 3, 0, Math.PI * 2);
                ctx.fill();
            });
        });
    }

    /* ========== Mood Emoji ========== */
    function moodEmoji(mood) {
        const emojis = { 1: '😞', 2: '😕', 3: '😐', 4: '🙂', 5: '😄' };
        return emojis[mood] || '😐';
    }

    function goalIcon(type) {
        const icons = {
            steps: '🚶', water: '💧', water_glasses: '💧',
            sleep: '😴', sleep_hours: '😴',
            calories: '🔥', exercise: '🏃', exercise_minutes: '🏃',
        };
        return icons[type] || '🎯';
    }

    /* ========== Render Sidebar ========== */
    function renderSidebar() {
        const views = [
            { id: 'dashboard', icon: '📊', label: 'Dashboard' },
            { id: 'log', icon: '📝', label: 'Log Metrics' },
            { id: 'goals', icon: '🎯', label: 'Goals' },
            { id: 'trends', icon: '📈', label: 'Trends' },
            { id: 'profile', icon: '👤', label: 'Profile' },
        ];
        return `
            <div class="sidebar">
                <div class="sidebar-header">
                    <div class="logo">🌿</div>
                    <h1>WellnessDashboard</h1>
                </div>
                <nav class="sidebar-nav">
                    ${views.map(v => `
                        <div class="nav-item ${AppState.currentView === v.id ? 'active' : ''}"
                             onclick="window.WD.navigate('${v.id}')">
                            <span class="nav-icon">${v.icon}</span>
                            ${v.label}
                        </div>
                    `).join('')}
                </nav>
                <div style="padding:16px 20px;font-size:0.75rem;color:#7F8C8D;border-top:1px solid rgba(255,255,255,0.1)">
                    WellnessDashboard v1.0
                </div>
            </div>`;
    }

    /* ========== Dashboard View ========== */
    async function renderDashboard() {
        if (!AppState.userId) return renderSetupPrompt();

        try {
            AppState.loading = true;
            const data = await api.get(`/dashboard/${AppState.userId}`);
            AppState.dashboardData = data;
            AppState.user = data.user;

            const score = data.score || {};
            const metrics = data.today_metrics || {};
            const streaks = data.streaks || [];
            const goalProgress = data.goal_progress || [];
            const weekly = data.weekly_summary || {};

            let html = `
                <div class="page-header">
                    <h2>Welcome back, ${data.user.first_name}!</h2>
                    <p>Here's your wellness overview for today</p>
                </div>

                <div class="card-grid">
                    <div class="card">
                        <div class="card-header"><h3>Wellness Score</h3></div>
                        <div class="score-gauge-container">
                            ${renderGauge(score.overall_score || 0)}
                        </div>
                        <div class="score-breakdown">
                            <div class="breakdown-item">
                                <div class="breakdown-value">${Math.round(score.bmi_score || 0)}</div>
                                <div class="breakdown-label">BMI (25%)</div>
                            </div>
                            <div class="breakdown-item">
                                <div class="breakdown-value">${Math.round(score.activity_score || 0)}</div>
                                <div class="breakdown-label">Activity (20%)</div>
                            </div>
                            <div class="breakdown-item">
                                <div class="breakdown-value">${Math.round(score.sleep_score || 0)}</div>
                                <div class="breakdown-label">Sleep (20%)</div>
                            </div>
                            <div class="breakdown-item">
                                <div class="breakdown-value">${Math.round(score.hydration_score || 0)}</div>
                                <div class="breakdown-label">Hydration (15%)</div>
                            </div>
                            <div class="breakdown-item">
                                <div class="breakdown-value">${Math.round(score.mood_score || 0)}</div>
                                <div class="breakdown-label">Mood (10%)</div>
                            </div>
                            <div class="breakdown-item">
                                <div class="breakdown-value">${Math.round(score.goal_score || 0)}</div>
                                <div class="breakdown-label">Goals (10%)</div>
                            </div>
                        </div>
                    </div>

                    <div class="card">
                        <div class="card-header"><h3>Today's Metrics</h3></div>
                        ${metrics ? `
                        <div class="card-grid" style="gap:12px">
                            <div class="stat-card">
                                <div class="stat-icon" style="background:rgba(74,144,217,0.1)">🚶</div>
                                <div class="stat-info">
                                    <h4>Steps</h4>
                                    <div class="stat-value">${(metrics.steps || 0).toLocaleString()}</div>
                                </div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-icon" style="background:rgba(52,152,219,0.1)">💧</div>
                                <div class="stat-info">
                                    <h4>Water</h4>
                                    <div class="stat-value">${metrics.water_glasses || 0} glasses</div>
                                </div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-icon" style="background:rgba(155,89,182,0.1)">😴</div>
                                <div class="stat-info">
                                    <h4>Sleep</h4>
                                    <div class="stat-value">${metrics.sleep_hours || 0} hrs</div>
                                </div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-icon" style="background:rgba(231,76,60,0.1)">🔥</div>
                                <div class="stat-info">
                                    <h4>Calories</h4>
                                    <div class="stat-value">${(metrics.calories || 0).toLocaleString()}</div>
                                </div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-icon" style="background:rgba(39,174,96,0.1)">🏃</div>
                                <div class="stat-info">
                                    <h4>Exercise</h4>
                                    <div class="stat-value">${metrics.exercise_minutes || 0} min</div>
                                </div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-icon" style="background:rgba(241,196,15,0.1)">${moodEmoji(metrics.mood)}</div>
                                <div class="stat-info">
                                    <h4>Mood</h4>
                                    <div class="stat-value">${metrics.mood || 3}/5</div>
                                </div>
                            </div>
                        </div>
                        ` : '<div class="empty-state"><div class="empty-icon">📝</div><h3>No metrics logged today</h3><p>Start by logging your daily metrics.</p><button class="btn btn-primary" onclick="window.WD.navigate('log')">Log Now</button></div>'}
                    </div>
                </div>

                <div class="card-grid">
                    <div class="card">
                        <div class="card-header"><h3>Active Streaks</h3></div>
                        <div style="display:flex;flex-wrap:wrap;gap:12px">
                            ${streaks.length ? streaks.map(s => `
                                <div class="streak-badge ${s.current_streak > 0 ? '' : 'inactive'}">
                                    ${goalIcon(s.goal_type)} ${s.goal_type}: ${s.current_streak} days
                                </div>
                            `).join('') : '<p style="color:var(--text-muted)">Set goals to start tracking streaks</p>'}
                        </div>
                    </div>

                    <div class="card">
                        <div class="card-header"><h3>Goal Progress</h3></div>
                        ${goalProgress.length ? goalProgress.map(g => `
                            <div class="progress-bar-container">
                                <div class="progress-bar-header">
                                    <span class="label">${goalIcon(g.goal_type)} ${g.goal_type}</span>
                                    <span class="value">${g.current_value} / ${g.target_value} ${g.unit}</span>
                                </div>
                                <div class="progress-bar">
                                    <div class="fill ${g.is_met ? 'success' : g.progress_pct >= 60 ? 'warning' : ''}"
                                         style="width:${Math.min(g.progress_pct, 100)}%"></div>
                                </div>
                            </div>
                        `).join('') : '<div class="empty-state"><div class="empty-icon">🎯</div><h3>No goals set</h3><button class="btn btn-primary" onclick="window.WD.navigate('goals')">Set Goals</button></div>'}
                    </div>
                </div>

                <div class="card">
                    <div class="card-header"><h3>Weekly Summary</h3></div>
                    ${weekly.entries ? `
                    <div class="card-grid" style="gap:12px">
                        <div class="stat-card">
                            <div class="stat-info">
                                <h4>Avg Steps</h4>
                                <div class="stat-value">${(weekly.avg_steps || 0).toLocaleString()}</div>
                            </div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-info">
                                <h4>Avg Sleep</h4>
                                <div class="stat-value">${weekly.avg_sleep_hours || 0} hrs</div>
                            </div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-info">
                                <h4>Avg Water</h4>
                                <div class="stat-value">${weekly.avg_water_glasses || 0}</div>
                            </div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-info">
                                <h4>Avg Mood</h4>
                                <div class="stat-value">${weekly.avg_mood || 0} ${moodEmoji(Math.round(weekly.avg_mood || 3))}</div>
                            </div>
                        </div>
                    </div>
                    ` : '<p style="color:var(--text-muted)">No data for this week yet.</p>'}
                </div>
            `;
            return html;
        } catch (err) {
            console.error('Dashboard error:', err);
            return renderSetupPrompt();
        }
    }

    /* ========== Setup Prompt ========== */
    function renderSetupPrompt() {
        return `
            <div class="page-header">
                <h2>Welcome to WellnessDashboard</h2>
                <p>Set up your profile to get started</p>
            </div>
            <div class="card" style="max-width:600px">
                <div class="card-header"><h3>Create Profile</h3></div>
                <form id="setup-form">
                    <div class="form-row">
                        <div class="form-group">
                            <label>First Name</label>
                            <input type="text" id="setup-fname" required>
                        </div>
                        <div class="form-group">
                            <label>Last Name</label>
                            <input type="text" id="setup-lname" required>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Email</label>
                        <input type="email" id="setup-email" required>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Date of Birth</label>
                            <input type="date" id="setup-dob">
                        </div>
                        <div class="form-group">
                            <label>Gender</label>
                            <select id="setup-gender">
                                <option value="">Select</option>
                                <option value="male">Male</option>
                                <option value="female">Female</option>
                                <option value="other">Other</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Height (cm)</label>
                            <input type="number" id="setup-height" min="50" max="300" step="0.1">
                        </div>
                        <div class="form-group">
                            <label>Weight (kg)</label>
                            <input type="number" id="setup-weight" min="20" max="500" step="0.1">
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Activity Level</label>
                        <select id="setup-activity">
                            <option value="sedentary">Sedentary</option>
                            <option value="lightly_active">Lightly Active</option>
                            <option value="moderately_active" selected>Moderately Active</option>
                            <option value="very_active">Very Active</option>
                            <option value="extra_active">Extra Active</option>
                        </select>
                    </div>
                    <button type="submit" class="btn btn-primary">Create Profile</button>
                </form>
            </div>
        `;
    }

    /* ========== Log Metrics View ========== */
    function renderLog() {
        if (!AppState.userId) return renderSetupPrompt();
        const today = new Date().toISOString().slice(0, 10);
        return `
            <div class="page-header">
                <h2>Log Daily Metrics</h2>
                <p>Record your health data for today</p>
            </div>
            <div class="card" style="max-width:700px">
                <form id="log-form">
                    <div class="form-group">
                        <label>Date</label>
                        <input type="date" id="log-date" value="${today}">
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Steps</label>
                            <input type="number" id="log-steps" min="0" value="0" placeholder="e.g. 8000">
                        </div>
                        <div class="form-group">
                            <label>Water (glasses)</label>
                            <input type="number" id="log-water" min="0" value="0" placeholder="e.g. 8">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Sleep (hours)</label>
                            <input type="number" id="log-sleep" min="0" max="24" step="0.5" value="0" placeholder="e.g. 7.5">
                        </div>
                        <div class="form-group">
                            <label>Weight (kg)</label>
                            <input type="number" id="log-weight" min="0" step="0.1" placeholder="Optional">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Calories</label>
                            <input type="number" id="log-calories" min="0" value="0" placeholder="e.g. 2000">
                        </div>
                        <div class="form-group">
                            <label>Exercise (minutes)</label>
                            <input type="number" id="log-exercise" min="0" value="0" placeholder="e.g. 30">
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Mood</label>
                        <div class="mood-selector" id="mood-selector">
                            <div class="mood-option" data-mood="1" onclick="window.WD.selectMood(1)">😞</div>
                            <div class="mood-option" data-mood="2" onclick="window.WD.selectMood(2)">😕</div>
                            <div class="mood-option selected" data-mood="3" onclick="window.WD.selectMood(3)">😐</div>
                            <div class="mood-option" data-mood="4" onclick="window.WD.selectMood(4)">🙂</div>
                            <div class="mood-option" data-mood="5" onclick="window.WD.selectMood(5)">😄</div>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Notes (optional)</label>
                        <textarea id="log-notes" rows="3" placeholder="How was your day?"></textarea>
                    </div>
                    <button type="submit" class="btn btn-success">Save Metrics</button>
                </form>
            </div>
        `;
    }

    /* ========== Goals View ========== */
    async function renderGoals() {
        if (!AppState.userId) return renderSetupPrompt();
        try {
            const goalsRes = await api.get(`/goals?user_id=${AppState.userId}`);
            const goals = goalsRes.goals || [];
            const progressRes = await api.get(`/progress/${AppState.userId}`);
            const progress = progressRes.progress || [];
            const streaksRes = await api.get(`/streaks/${AppState.userId}`);
            const streaks = streaksRes.streaks || [];

            const streakMap = {};
            streaks.forEach(s => { streakMap[s.goal_type] = s; });
            const progressMap = {};
            progress.forEach(p => { progressMap[p.goal_type] = p; });

            let html = `
                <div class="page-header">
                    <h2>Wellness Goals</h2>
                    <p>Set and track your daily wellness targets</p>
                </div>

                <div class="card" style="max-width:600px;margin-bottom:24px">
                    <div class="card-header"><h3>Add New Goal</h3></div>
                    <form id="goal-form">
                        <div class="form-row">
                            <div class="form-group">
                                <label>Goal Type</label>
                                <select id="goal-type">
                                    <option value="steps">Daily Steps</option>
                                    <option value="water_glasses">Water (glasses)</option>
                                    <option value="sleep_hours">Sleep (hours)</option>
                                    <option value="calories">Calories (max)</option>
                                    <option value="exercise_minutes">Exercise (minutes)</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>Target Value</label>
                                <input type="number" id="goal-target" min="1" step="any" required placeholder="e.g. 10000">
                            </div>
                        </div>
                        <button type="submit" class="btn btn-primary">Set Goal</button>
                    </form>
                </div>

                <div class="card-grid">
                    ${goals.length ? goals.map(g => {
                        const p = progressMap[g.goal_type] || {};
                        const s = streakMap[g.goal_type] || {};
                        return `
                        <div class="goal-card ${p.is_met ? 'met' : ''}">
                            <div class="goal-icon">${goalIcon(g.goal_type)}</div>
                            <div class="goal-type">${g.goal_type.replace(/_/g, ' ')}</div>
                            <div class="goal-target">${g.target_value} ${g.unit}</div>
                            <div class="progress-bar-container">
                                <div class="progress-bar-header">
                                    <span class="label">${p.current_value || 0} / ${g.target_value}</span>
                                    <span class="value">${Math.round(p.progress_pct || 0)}%</span>
                                </div>
                                <div class="progress-bar">
                                    <div class="fill ${p.is_met ? 'success' : ''}"
                                         style="width:${Math.min(p.progress_pct || 0, 100)}%"></div>
                                </div>
                            </div>
                            <div style="margin-top:12px">
                                <span class="streak-badge ${(s.current_streak || 0) > 0 ? '' : 'inactive'}">
                                    🔥 ${s.current_streak || 0} day streak
                                </span>
                            </div>
                            <div style="margin-top:8px;font-size:0.8rem;color:var(--text-muted)">
                                Best streak: ${s.longest_streak || 0} days
                            </div>
                            <button class="btn btn-outline" style="margin-top:12px;font-size:0.8rem;padding:6px 12px"
                                    onclick="window.WD.deleteGoal('${g.id}')">Remove</button>
                        </div>`;
                    }).join('') : '<div class="empty-state" style="grid-column:1/-1"><div class="empty-icon">🎯</div><h3>No goals yet</h3><p>Set your first wellness goal above.</p></div>'}
                </div>
            `;
            return html;
        } catch (err) {
            console.error('Goals error:', err);
            return '<div class="card"><p>Error loading goals.</p></div>';
        }
    }

    /* ========== Trends View ========== */
    async function renderTrends() {
        if (!AppState.userId) return renderSetupPrompt();
        try {
            const trends7 = await api.get(`/trends/${AppState.userId}?days=7`);
            const trends30 = await api.get(`/trends/${AppState.userId}?days=30`);
            AppState.trends = { week: trends7, month: trends30 };

            let html = `
                <div class="page-header">
                    <h2>Health Trends</h2>
                    <p>Track your progress over time</p>
                </div>

                <div class="tabs" id="trend-tabs">
                    <div class="tab active" data-period="7" onclick="window.WD.switchTrendTab(7)">7-Day</div>
                    <div class="tab" data-period="30" onclick="window.WD.switchTrendTab(30)">30-Day</div>
                </div>

                <div id="trend-charts">
                    <div class="card">
                        <div class="card-header"><h3>Steps</h3></div>
                        <div class="chart-container">
                            <canvas id="chart-steps" class="chart-canvas"></canvas>
                        </div>
                    </div>
                    <div class="card-grid">
                        <div class="card">
                            <div class="card-header"><h3>Sleep Hours</h3></div>
                            <div class="chart-container">
                                <canvas id="chart-sleep" class="chart-canvas"></canvas>
                            </div>
                        </div>
                        <div class="card">
                            <div class="card-header"><h3>Water Intake</h3></div>
                            <div class="chart-container">
                                <canvas id="chart-water" class="chart-canvas"></canvas>
                            </div>
                        </div>
                    </div>
                    <div class="card-grid">
                        <div class="card">
                            <div class="card-header"><h3>Mood</h3></div>
                            <div class="chart-container">
                                <canvas id="chart-mood" class="chart-canvas"></canvas>
                            </div>
                        </div>
                        <div class="card">
                            <div class="card-header"><h3>Exercise Minutes</h3></div>
                            <div class="chart-container">
                                <canvas id="chart-exercise" class="chart-canvas"></canvas>
                            </div>
                        </div>
                    </div>
                    <div class="card-grid">
                        <div class="card">
                            <div class="card-header"><h3>Calories</h3></div>
                            <div class="chart-container">
                                <canvas id="chart-calories" class="chart-canvas"></canvas>
                            </div>
                        </div>
                        <div class="card">
                            <div class="card-header"><h3>Weight</h3></div>
                            <div class="chart-container">
                                <canvas id="chart-weight" class="chart-canvas"></canvas>
                            </div>
                        </div>
                    </div>
                </div>
            `;
            return html;
        } catch (err) {
            console.error('Trends error:', err);
            return '<div class="card"><p>Error loading trends.</p></div>';
        }
    }

    function drawTrendCharts(period) {
        const data = period === 7 ? AppState.trends?.week : AppState.trends?.month;
        if (!data || !data.dates || data.dates.length === 0) return;

        const labels = data.dates;
        drawLineChart('chart-steps', labels, [{ data: data.steps }]);
        drawLineChart('chart-sleep', labels, [{ data: data.sleep_hours }]);
        drawLineChart('chart-water', labels, [{ data: data.water_glasses }]);
        drawLineChart('chart-mood', labels, [{ data: data.mood }]);
        drawLineChart('chart-exercise', labels, [{ data: data.exercise_minutes }]);
        drawLineChart('chart-calories', labels, [{ data: data.calories }]);
        drawLineChart('chart-weight', labels, [{ data: data.weight_kg }]);
    }

    /* ========== Profile View ========== */
    async function renderProfile() {
        if (!AppState.userId) return renderSetupPrompt();
        try {
            const user = await api.get(`/profiles/${AppState.userId}`);
            AppState.user = user;

            const scoreRes = await api.get(`/score/${AppState.userId}`).catch(() => ({}));

            return `
                <div class="page-header">
                    <h2>My Profile</h2>
                    <p>Manage your personal information</p>
                </div>
                <div class="card-grid">
                    <div class="card">
                        <div class="card-header"><h3>Personal Info</h3></div>
                        <form id="profile-form">
                            <div class="form-row">
                                <div class="form-group">
                                    <label>First Name</label>
                                    <input type="text" id="prof-fname" value="${user.first_name || ''}" required>
                                </div>
                                <div class="form-group">
                                    <label>Last Name</label>
                                    <input type="text" id="prof-lname" value="${user.last_name || ''}" required>
                                </div>
                            </div>
                            <div class="form-group">
                                <label>Email</label>
                                <input type="email" value="${user.email || ''}" disabled>
                            </div>
                            <div class="form-row">
                                <div class="form-group">
                                    <label>Date of Birth</label>
                                    <input type="date" id="prof-dob" value="${user.date_of_birth || ''}">
                                </div>
                                <div class="form-group">
                                    <label>Gender</label>
                                    <select id="prof-gender">
                                        <option value="" ${!user.gender ? 'selected' : ''}>Select</option>
                                        <option value="male" ${user.gender === 'male' ? 'selected' : ''}>Male</option>
                                        <option value="female" ${user.gender === 'female' ? 'selected' : ''}>Female</option>
                                        <option value="other" ${user.gender === 'other' ? 'selected' : ''}>Other</option>
                                    </select>
                                </div>
                            </div>
                            <div class="form-row">
                                <div class="form-group">
                                    <label>Height (cm)</label>
                                    <input type="number" id="prof-height" value="${user.height_cm || ''}" min="50" max="300" step="0.1">
                                </div>
                                <div class="form-group">
                                    <label>Weight (kg)</label>
                                    <input type="number" id="prof-weight" value="${user.weight_kg || ''}" min="20" max="500" step="0.1">
                                </div>
                            </div>
                            <div class="form-group">
                                <label>Activity Level</label>
                                <select id="prof-activity">
                                    ${['sedentary','lightly_active','moderately_active','very_active','extra_active'].map(
                                        l => `<option value="${l}" ${user.activity_level === l ? 'selected' : ''}>${l.replace(/_/g, ' ')}</option>`
                                    ).join('')}
                                </select>
                            </div>
                            <button type="submit" class="btn btn-primary">Update Profile</button>
                        </form>
                    </div>
                    <div class="card">
                        <div class="card-header"><h3>Health Summary</h3></div>
                        <div style="text-align:center;padding:16px">
                            <div style="font-size:3rem;margin-bottom:8px">🧍</div>
                            ${user.bmi ? `
                                <div style="font-size:2rem;font-weight:700">${user.bmi}</div>
                                <div style="color:var(--text-secondary)">BMI (${user.bmi_category})</div>
                            ` : '<p style="color:var(--text-muted)">Add height and weight to see BMI</p>'}
                        </div>
                        ${user.age ? `<p style="text-align:center;margin-top:8px">Age: <strong>${user.age}</strong> years</p>` : ''}
                        ${user.activity_level ? `<p style="text-align:center;color:var(--text-secondary)">Activity: ${user.activity_level.replace(/_/g, ' ')}</p>` : ''}
                    </div>
                </div>
            `;
        } catch (err) {
            console.error('Profile error:', err);
            return renderSetupPrompt();
        }
    }

    /* ========== Main Render ========== */
    async function renderApp() {
        const root = document.getElementById('root');
        let content = '';

        switch (AppState.currentView) {
            case 'dashboard': content = await renderDashboard(); break;
            case 'log': content = renderLog(); break;
            case 'goals': content = await renderGoals(); break;
            case 'trends': content = await renderTrends(); break;
            case 'profile': content = await renderProfile(); break;
            default: content = await renderDashboard();
        }

        root.innerHTML = `
            <div class="app-container">
                ${renderSidebar()}
                <main class="main-content">${content}</main>
            </div>
        `;

        attachEventListeners();

        // Draw charts after render
        if (AppState.currentView === 'trends') {
            setTimeout(() => drawTrendCharts(7), 100);
        }
    }

    /* ========== Event Listeners ========== */
    function attachEventListeners() {
        // Setup form
        const setupForm = document.getElementById('setup-form');
        if (setupForm) {
            setupForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                try {
                    const profile = await api.post('/profiles', {
                        first_name: document.getElementById('setup-fname').value,
                        last_name: document.getElementById('setup-lname').value,
                        email: document.getElementById('setup-email').value,
                        date_of_birth: document.getElementById('setup-dob').value || null,
                        gender: document.getElementById('setup-gender').value || null,
                        height_cm: parseFloat(document.getElementById('setup-height').value) || null,
                        weight_kg: parseFloat(document.getElementById('setup-weight').value) || null,
                        activity_level: document.getElementById('setup-activity').value,
                    });
                    AppState.userId = profile.id;
                    AppState.user = profile;
                    localStorage.setItem('wd_user_id', profile.id);
                    showToast('Profile created!', 'success');
                    navigate('dashboard');
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        }

        // Log form
        const logForm = document.getElementById('log-form');
        if (logForm) {
            logForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                try {
                    const selectedMood = document.querySelector('.mood-option.selected');
                    await api.post('/metrics', {
                        user_id: AppState.userId,
                        date: document.getElementById('log-date').value,
                        steps: parseInt(document.getElementById('log-steps').value) || 0,
                        water_glasses: parseInt(document.getElementById('log-water').value) || 0,
                        sleep_hours: parseFloat(document.getElementById('log-sleep').value) || 0,
                        weight_kg: parseFloat(document.getElementById('log-weight').value) || null,
                        calories: parseInt(document.getElementById('log-calories').value) || 0,
                        mood: selectedMood ? parseInt(selectedMood.dataset.mood) : 3,
                        exercise_minutes: parseInt(document.getElementById('log-exercise').value) || 0,
                        notes: document.getElementById('log-notes').value || null,
                    });
                    showToast('Metrics logged!', 'success');
                    navigate('dashboard');
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        }

        // Goal form
        const goalForm = document.getElementById('goal-form');
        if (goalForm) {
            goalForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                try {
                    await api.post('/goals', {
                        user_id: AppState.userId,
                        goal_type: document.getElementById('goal-type').value,
                        target_value: parseFloat(document.getElementById('goal-target').value),
                    });
                    showToast('Goal created!', 'success');
                    renderApp();
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        }

        // Profile form
        const profileForm = document.getElementById('profile-form');
        if (profileForm) {
            profileForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                try {
                    await api.put(`/profiles/${AppState.userId}`, {
                        first_name: document.getElementById('prof-fname').value,
                        last_name: document.getElementById('prof-lname').value,
                        date_of_birth: document.getElementById('prof-dob').value || null,
                        gender: document.getElementById('prof-gender').value || null,
                        height_cm: parseFloat(document.getElementById('prof-height').value) || null,
                        weight_kg: parseFloat(document.getElementById('prof-weight').value) || null,
                        activity_level: document.getElementById('prof-activity').value,
                    });
                    showToast('Profile updated!', 'success');
                    renderApp();
                } catch (err) {
                    showToast(err.message, 'error');
                }
            });
        }
    }

    /* ========== Public API ========== */
    window.WD = {
        navigate,
        selectMood(val) {
            document.querySelectorAll('.mood-option').forEach(el => el.classList.remove('selected'));
            const target = document.querySelector(`.mood-option[data-mood="${val}"]`);
            if (target) target.classList.add('selected');
        },
        async deleteGoal(goalId) {
            try {
                await api.del(`/goals/${goalId}`);
                showToast('Goal removed', 'info');
                renderApp();
            } catch (err) {
                showToast(err.message, 'error');
            }
        },
        switchTrendTab(period) {
            document.querySelectorAll('#trend-tabs .tab').forEach(t => t.classList.remove('active'));
            const target = document.querySelector(`#trend-tabs .tab[data-period="${period}"]`);
            if (target) target.classList.add('active');
            setTimeout(() => drawTrendCharts(period), 50);
        },
    };

    /* ========== Init ========== */
    async function init() {
        // Check for stored user
        const storedId = localStorage.getItem('wd_user_id');
        if (storedId) {
            try {
                const user = await api.get(`/profiles/${storedId}`);
                AppState.userId = user.id;
                AppState.user = user;
            } catch {
                localStorage.removeItem('wd_user_id');
            }
        }

        // If no stored user, try to load the demo user
        if (!AppState.userId) {
            try {
                const res = await api.get('/profiles?limit=1');
                if (res.profiles && res.profiles.length > 0) {
                    AppState.userId = res.profiles[0].id;
                    AppState.user = res.profiles[0];
                    localStorage.setItem('wd_user_id', AppState.userId);
                }
            } catch { /* ignore */ }
        }

        window.addEventListener('hashchange', handleHashChange);
        handleHashChange();
    }

    // Start
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
