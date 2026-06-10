/**
 * upload.js — File upload, drag-and-drop, and preview rendering
 */

const UploadModule = (() => {
  let sessionId = null;
  let currentPreview = null;

  const dropZone    = document.getElementById('dropZone');
  const fileInput   = document.getElementById('fileInput');
  const uploadProgress = document.getElementById('uploadProgress');
  const uploadFileName = document.getElementById('uploadFileName');
  const uploadBar   = document.getElementById('uploadBar');
  const uploadPct   = document.getElementById('uploadPct');
  const quickStats  = document.getElementById('quickStats');
  const statsGrid   = document.getElementById('statsGrid');
  const previewCard = document.getElementById('previewCard');
  const previewInfo = document.getElementById('previewInfo');

  function init() {
    // Drag and drop events
    dropZone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropZone.classList.add('drag-over');
    });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropZone.classList.remove('drag-over');
      const file = e.dataTransfer.files[0];
      if (file) handleFile(file);
    });

    // Click to browse
    dropZone.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', () => {
      if (fileInput.files[0]) handleFile(fileInput.files[0]);
    });
  }

  function handleFile(file) {
    // Validation
    const maxSize = 50 * 1024 * 1024;
    const allowed = ['csv', 'xlsx', 'xls'];
    const ext = file.name.split('.').pop().toLowerCase();

    if (!allowed.includes(ext)) {
      Main.showToast('Only CSV and Excel files are supported.', 'error');
      return;
    }
    if (file.size > maxSize) {
      Main.showToast('File exceeds the 50 MB limit.', 'error');
      return;
    }

    uploadFile(file);
  }

  function uploadFile(file) {
    // Show progress
    uploadProgress.classList.remove('d-none');
    uploadFileName.textContent = file.name;
    uploadBar.style.width = '0%';
    uploadPct.textContent = '0%';
    previewCard.classList.add('d-none');
    quickStats.classList.add('d-none');

    Main.setStatus('processing', 'Uploading…');

    const formData = new FormData();
    formData.append('file', file);

    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/upload');

    xhr.upload.addEventListener('progress', (e) => {
      if (e.lengthComputable) {
        const pct = Math.round((e.loaded / e.total) * 100);
        uploadBar.style.width = pct + '%';
        uploadPct.textContent = pct + '%';
      }
    });

    xhr.addEventListener('load', () => {
      if (xhr.status === 200) {
        const data = JSON.parse(xhr.responseText);
        sessionId = data.session_id;
        currentPreview = data.preview;
        Main.setSessionId(sessionId);
        Main.setStatus('ready', 'File loaded');
        Main.showToast(`"${file.name}" uploaded successfully!`, 'success');

        renderQuickStats(data.quick_stats);
        renderPreviewTable(data.preview);

        uploadBar.style.width = '100%';
        uploadPct.textContent = '100%';
      } else {
        let err = 'Upload failed.';
        try { err = JSON.parse(xhr.responseText).error || err; } catch(e) {}
        Main.showToast(err, 'error');
        Main.setStatus('error', 'Upload failed');
      }
    });

    xhr.addEventListener('error', () => {
      Main.showToast('Network error during upload.', 'error');
      Main.setStatus('error', 'Network error');
    });

    xhr.send(formData);
  }

  function renderQuickStats(stats) {
    quickStats.classList.remove('d-none');

    const missingCount = Object.keys(stats.missing_cols).length;
    const totalMissing = Object.values(stats.missing_cols).reduce((a, b) => a + b, 0);

    statsGrid.innerHTML = `
      ${statCard(stats.total_rows.toLocaleString(), 'Total Rows', 'bi-list-ul', 'purple')}
      ${statCard(stats.total_cols, 'Columns', 'bi-columns-gap', 'cyan')}
      ${statCard(missingCount, 'Cols with Nulls', 'bi-slash-circle', missingCount > 0 ? 'amber' : 'green')}
      ${statCard(stats.duplicate_rows, 'Duplicate Rows', 'bi-copy', stats.duplicate_rows > 0 ? 'red' : 'green')}
    `;
  }

  function statCard(value, label, icon, color) {
    return `
      <div class="stat-card">
        <div class="stat-value">${value}</div>
        <div class="stat-label"><i class="bi ${icon} me-1"></i>${label}</div>
      </div>`;
  }

  function renderPreviewTable(preview) {
    const thead = document.querySelector('#previewTable thead');
    const tbody = document.querySelector('#previewTable tbody');
    previewInfo.textContent = `Showing ${Math.min(preview.rows.length, 100)} of ${preview.total_rows.toLocaleString()} rows`;

    thead.innerHTML = '<tr>' + preview.columns.map(c => `<th title="${c}">${c}</th>`).join('') + '</tr>';

    tbody.innerHTML = preview.rows.map(row =>
      '<tr>' + row.map(cell => {
        const isNull = cell === null || cell === '' || cell === 'nan' || cell === 'None';
        return `<td class="${isNull ? 'null-cell' : ''}">${isNull ? '∅ null' : escapeHtml(String(cell))}</td>`;
      }).join('') + '</tr>'
    ).join('');

    previewCard.classList.remove('d-none');
  }

  function escapeHtml(str) {
    return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }

  function getSessionId() { return sessionId; }

  return { init, getSessionId, renderPreviewTable };
})();

document.addEventListener('DOMContentLoaded', () => UploadModule.init());
