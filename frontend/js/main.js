/**
 * main.js — App controller: step navigation, toasts, loading overlay,
 *           global state, and download handler
 */

const Main = (() => {
  let _sessionId = null;
  let _currentStep = 1;

  // ------------------------------------------------------------------
  // Step navigation
  // ------------------------------------------------------------------
  function goToStep(n) {
    _currentStep = n;
    document.querySelectorAll('.app-step').forEach(el => el.classList.add('d-none'));
    document.getElementById(`step${n}`).classList.remove('d-none');
    updateStepIndicators(n);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function updateStepIndicators(active) {
    document.querySelectorAll('.step-item').forEach(el => {
      const s = parseInt(el.dataset.step);
      el.classList.remove('active', 'completed');
      if (s === active)    el.classList.add('active');
      if (s < active)      el.classList.add('completed');
    });
    document.querySelectorAll('.step-connector').forEach((el, i) => {
      el.classList.toggle('active', i < active - 1);
    });
  }

  // ------------------------------------------------------------------
  // Status badge
  // ------------------------------------------------------------------
  function setStatus(type, label) {
    const badge = document.getElementById('statusBadge');
    const dot   = badge.querySelector('.status-dot');
    badge.className = 'badge-status ' + type;
    badge.querySelector('span:last-child').textContent = ' ' + label;
    const colors = { ready: '#10b981', processing: '#f59e0b', error: '#ef4444' };
    dot.style.background = colors[type] || '#10b981';
  }

  // ------------------------------------------------------------------
  // Loading overlay
  // ------------------------------------------------------------------
  function showLoading(title, steps) {
    document.getElementById('loadingText').textContent = title;
    const stepsEl = document.getElementById('loadingSteps');
    stepsEl.innerHTML = steps.map((s, i) => `
      <div class="loading-step ${i === 0 ? 'active' : ''}" id="lstep_${i}">
        <i class="bi ${i === 0 ? 'bi-arrow-right-circle-fill' : 'bi-circle'}"></i> ${s}
      </div>`).join('');
    document.getElementById('loadingOverlay').classList.remove('d-none');

    // Animate steps sequentially
    let cur = 0;
    const interval = setInterval(() => {
      if (cur > 0) {
        const prev = document.getElementById(`lstep_${cur - 1}`);
        if (prev) { prev.className = 'loading-step done'; prev.querySelector('i').className = 'bi bi-check-circle-fill'; }
      }
      const next = document.getElementById(`lstep_${cur}`);
      if (next) { next.className = 'loading-step active'; next.querySelector('i').className = 'bi bi-arrow-right-circle-fill'; }
      cur++;
      if (cur >= steps.length) clearInterval(interval);
    }, 700);

    stepsEl._interval = interval;
  }

  function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    const stepsEl = document.getElementById('loadingSteps');
    if (stepsEl._interval) clearInterval(stepsEl._interval);
    overlay.classList.add('d-none');
  }

  // ------------------------------------------------------------------
  // Toast notifications
  // ------------------------------------------------------------------
  function showToast(msg, type = 'info') {
    const icons = { success: 'bi-check-circle-fill', error: 'bi-x-circle-fill', info: 'bi-info-circle-fill', warning: 'bi-exclamation-triangle-fill' };
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast-item ${type}`;
    toast.innerHTML = `
      <i class="bi ${icons[type] || icons.info} toast-icon"></i>
      <span class="toast-msg">${msg}</span>
      <button class="toast-close" onclick="this.closest('.toast-item').remove()">×</button>`;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 5000);
  }

  // ------------------------------------------------------------------
  // Session
  // ------------------------------------------------------------------
  function setSessionId(id) { _sessionId = id; }
  function getSessionId()    { return _sessionId; }

  // ------------------------------------------------------------------
  // Download
  // ------------------------------------------------------------------
  window.downloadFile = function(format) {
    if (!_sessionId) { showToast('No active session.', 'warning'); return; }
    const url = `/api/download/${_sessionId}/${format}`;
    const a = document.createElement('a');
    a.href = url; a.target = '_blank';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    showToast(`Download started (${format.toUpperCase()})`, 'success');
  };

  // ------------------------------------------------------------------
  // Tab switching
  // ------------------------------------------------------------------
  function initTabs() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => { p.classList.remove('active'); p.classList.add('d-none'); });
        btn.classList.add('active');
        const panel = document.getElementById('tab' + capitalize(btn.dataset.tab));
        if (panel) { panel.classList.remove('d-none'); panel.classList.add('active'); }
      });
    });
  }

  function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

  // ------------------------------------------------------------------
  // Button wiring
  // ------------------------------------------------------------------
  function initButtons() {
    // Step 1 → 2
    document.getElementById('btnNext1').addEventListener('click', () => {
      if (!_sessionId) { showToast('Please upload a file first.', 'warning'); return; }
      goToStep(2);
    });

    // Step 2 → back to 1
    document.getElementById('btnBack1').addEventListener('click', () => goToStep(1));

    // Step 2 → Run cleaning
    document.getElementById('btnRunCleaning').addEventListener('click', () => CleaningModule.runCleaning());

    // Step 3 → back to 2
    document.getElementById('btnBack2').addEventListener('click', () => goToStep(2));

    // Step 3 → Step 4 (Export)
    document.getElementById('btnGoExport').addEventListener('click', () => goToStep(4));

    // Step 4 → back to 3
    document.getElementById('btnBack3').addEventListener('click', () => goToStep(3));

    // Start over
    document.getElementById('btnStartOver').addEventListener('click', () => {
      _sessionId = null;
      _currentStep = 1;
      document.getElementById('fileInput').value = '';
      document.getElementById('uploadProgress').classList.add('d-none');
      document.getElementById('quickStats').classList.add('d-none');
      document.getElementById('previewCard').classList.add('d-none');
      document.getElementById('cleaningBanner').classList.add('d-none');
      document.getElementById('overviewCards').innerHTML = '';
      document.getElementById('chartsContainer').innerHTML = '';
      document.getElementById('reportContainer').innerHTML = '';
      document.getElementById('insightsList').innerHTML = '';
      setStatus('ready', 'Ready');
      goToStep(1);
      showToast('Session cleared. Ready for a new file.', 'info');
    });
  }

  // ------------------------------------------------------------------
  // Init
  // ------------------------------------------------------------------
  document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initButtons();
    setStatus('ready', 'Ready');
  });

  return { goToStep, setStatus, showToast, showLoading, hideLoading, setSessionId, getSessionId };
})();
