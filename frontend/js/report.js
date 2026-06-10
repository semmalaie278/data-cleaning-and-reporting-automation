/**
 * report.js — Renders the full analysis report, cleaning banner,
 *             overview cards, tables, and insights
 */

const ReportModule = (() => {

  function renderAll(report, cleaningReport, preview) {
    renderCleaningBanner(cleaningReport);
    renderOverviewCards(report);
    renderCleanedPreview(preview);
    renderFullReport(report);
    renderInsights(report.insights || []);
  }

  // ------------------------------------------------------------------
  // Cleaning Banner
  // ------------------------------------------------------------------
  function renderCleaningBanner(cr) {
    const banner = document.getElementById('cleaningBanner');
    if (!cr || !cr.steps || cr.steps.length === 0) return;
    banner.classList.remove('d-none');
    banner.innerHTML = cr.steps.map(s => `
      <div class="banner-step">
        <i class="bi bi-check-circle-fill"></i>
        <strong>${s.step}:</strong>&nbsp;${s.detail}
      </div>`).join('');
  }

  // ------------------------------------------------------------------
  // Overview metric cards
  // ------------------------------------------------------------------
  function renderOverviewCards(report) {
    const overview = report.overview || {};
    const missing  = report.missing_analysis || [];
    const totalMissing = missing.reduce((a, m) => a + m.missing_count, 0);

    const cards = [
      { value: fmt(overview.cleaned_rows),    label: 'Total Records',   icon: 'bi-list-ul',         color: 'purple' },
      { value: fmt(overview.cleaned_cols),    label: 'Columns',         icon: 'bi-columns-gap',      color: 'cyan' },
      { value: fmt(overview.rows_removed),    label: 'Rows Removed',    icon: 'bi-trash3',           color: overview.rows_removed > 0 ? 'amber' : 'green' },
      { value: fmt(totalMissing),             label: 'Missing Cells',   icon: 'bi-slash-circle',     color: totalMissing > 0 ? 'red' : 'green' },
      { value: `${overview.memory_usage_kb} KB`, label: 'Memory Usage', icon: 'bi-memory',          color: 'pink' },
      { value: fmt((report.statistical_summary ? Object.keys(report.statistical_summary).length : 0)),
        label: 'Numeric Columns', icon: 'bi-123', color: 'amber' },
    ];

    document.getElementById('overviewCards').innerHTML = cards.map(c => `
      <div class="col-sm-6 col-lg-4">
        <div class="metric-card">
          <div class="metric-icon ${c.color}"><i class="bi ${c.icon}"></i></div>
          <div class="metric-content">
            <div class="metric-value">${c.value}</div>
            <div class="metric-label">${c.label}</div>
          </div>
        </div>
      </div>`).join('');

    // Missing analysis table
    const missing_analysis = report.missing_analysis || [];
    const withMissing = missing_analysis.filter(m => m.missing_count > 0);
    if (withMissing.length > 0) {
      document.getElementById('missingAnalysisRow').innerHTML = `
        <div class="col-12">
          <div class="report-section">
            <div class="report-section-title"><i class="bi bi-slash-circle me-2"></i>Missing Value Analysis</div>
            <div style="overflow-x:auto">
              <table class="report-table">
                <thead>
                  <tr>
                    <th>Column</th><th>Missing Count</th><th>Missing %</th><th>Present</th><th>Severity</th>
                  </tr>
                </thead>
                <tbody>
                  ${withMissing.map(m => {
                    const barW = Math.min(120, Math.round(m.missing_pct * 1.2));
                    const severity = m.missing_pct > 30 ? 'text-red' : m.missing_pct > 10 ? 'text-yellow' : 'text-green';
                    return `<tr>
                      <td>${m.column}</td>
                      <td>${m.missing_count.toLocaleString()}</td>
                      <td class="${severity}">${m.missing_pct}%</td>
                      <td>${m.present_count.toLocaleString()}</td>
                      <td>
                        <div class="missing-bar-wrap">
                          <div class="missing-bar" style="width:${barW}px"></div>
                          <span class="${severity}">${m.missing_pct > 30 ? '⚠ High' : m.missing_pct > 10 ? '△ Medium' : '✓ Low'}</span>
                        </div>
                      </td>
                    </tr>`;
                  }).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>`;
    }
  }

  // ------------------------------------------------------------------
  // Cleaned Data Preview Table
  // ------------------------------------------------------------------
  function renderCleanedPreview(preview) {
    if (!preview) return;
    const thead = document.querySelector('#cleanedTable thead');
    const tbody = document.querySelector('#cleanedTable tbody');

    thead.innerHTML = '<tr>' + preview.columns.map(c => `<th title="${c}">${c}</th>`).join('') + '</tr>';
    tbody.innerHTML = preview.rows.map(row =>
      '<tr>' + row.map(cell => {
        const isNull = cell === null || cell === '' || cell === 'nan' || cell === 'None';
        return `<td class="${isNull ? 'null-cell' : ''}">${isNull ? '∅ null' : esc(String(cell))}</td>`;
      }).join('') + '</tr>'
    ).join('');
  }

  // ------------------------------------------------------------------
  // Full Report sections
  // ------------------------------------------------------------------
  function renderFullReport(report) {
    const container = document.getElementById('reportContainer');
    container.innerHTML = '';

    // Data Types
    const dtypes = report.dtype_summary || [];
    container.appendChild(buildSection(
      'Data Type Summary',
      'bi-tag-fill',
      `<table class="report-table">
        <thead><tr><th>Column</th><th>Type</th><th>Kind</th><th>Unique Values</th><th>Non-Null</th></tr></thead>
        <tbody>${dtypes.map(d => `<tr>
          <td>${d.column}</td>
          <td><code>${d.dtype}</code></td>
          <td>${kindBadge(d.kind)}</td>
          <td>${d.unique_values.toLocaleString()}</td>
          <td>${d.non_null.toLocaleString()}</td>
        </tr>`).join('')}</tbody>
      </table>`
    ));

    // Statistical Summary
    const stats = report.statistical_summary || {};
    if (Object.keys(stats).length > 0) {
      const statKeys = ['count','mean','std','min','25%','50%','75%','max','skewness','kurtosis'];
      const rows = Object.entries(stats).map(([col, s]) =>
        `<tr><td>${col}</td>${statKeys.map(k => `<td>${s[k] != null ? fmtNum(s[k]) : '—'}</td>`).join('')}</tr>`
      ).join('');
      container.appendChild(buildSection(
        'Statistical Summary',
        'bi-calculator',
        `<div style="overflow-x:auto"><table class="report-table">
          <thead><tr><th>Column</th>${statKeys.map(k => `<th>${k}</th>`).join('')}</tr></thead>
          <tbody>${rows}</tbody>
        </table></div>`
      ));
    }

    // Column Profiles
    const profiles = report.column_profiles || [];
    if (profiles.length > 0) {
      const rows = profiles.map(p => {
        let extra = '';
        if (p.type === 'numeric') extra = `Min: ${fmtNum(p.min)} | Max: ${fmtNum(p.max)} | Mean: ${fmtNum(p.mean)}`;
        else if (p.type === 'categorical' && p.top_values) {
          extra = p.top_values.map(v => `${esc(v.value)} (${v.count})`).join(', ');
        }
        return `<tr>
          <td>${p.column}</td>
          <td>${kindBadge(p.type)}</td>
          <td>${p.unique_count.toLocaleString()}</td>
          <td>${p.null_count.toLocaleString()}</td>
          <td style="max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${extra}</td>
        </tr>`;
      }).join('');
      container.appendChild(buildSection(
        'Column Profiles',
        'bi-person-lines-fill',
        `<div style="overflow-x:auto"><table class="report-table">
          <thead><tr><th>Column</th><th>Kind</th><th>Unique</th><th>Nulls</th><th>Details</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>`
      ));
    }
  }

  // ------------------------------------------------------------------
  // Insights
  // ------------------------------------------------------------------
  function renderInsights(insights) {
    const list = document.getElementById('insightsList');
    if (!insights.length) {
      list.innerHTML = '<p class="text-muted-custom">No insights generated.</p>';
      return;
    }
    list.innerHTML = insights.map(txt => {
      const icon = txt.startsWith('✅') ? '✅' : txt.startsWith('⚠') ? '⚠️' : txt.startsWith('🔗') ? '🔗' : txt.startsWith('📈') ? '📈' : '📊';
      const clean = txt.replace(/^[\u{1F300}-\u{1FFFF}\u{2600}-\u{26FF}✅⚠🔗📈📊🧹]\s*/u, '');
      return `<div class="insight-item">
        <span class="insight-icon">${icon}</span>
        <span class="insight-text">${esc(clean)}</span>
      </div>`;
    }).join('');
  }

  // ------------------------------------------------------------------
  // Helpers
  // ------------------------------------------------------------------
  function buildSection(title, icon, innerHtml) {
    const div = document.createElement('div');
    div.className = 'report-section';
    div.innerHTML = `
      <div class="report-section-title"><i class="bi ${icon} me-2"></i>${title}</div>
      ${innerHtml}`;
    return div;
  }

  function kindBadge(kind) {
    const map = {
      'numeric':          ['text-cyan',   'bi-123'],
      'datetime':         ['text-purple', 'bi-calendar-event'],
      'categorical':      ['text-amber',  'bi-tag'],
      'Text/Categorical': ['text-amber',  'bi-tag'],
      'Numeric':          ['text-cyan',   'bi-123'],
      'DateTime':         ['text-purple', 'bi-calendar-event'],
    };
    const [cls, ic] = map[kind] || ['text-muted-custom', 'bi-question'];
    return `<span class="${cls}"><i class="bi ${ic} me-1"></i>${kind}</span>`;
  }

  function fmt(v) { return v !== undefined && v !== null ? Number(v).toLocaleString() : '—'; }
  function fmtNum(v) { return v !== null && v !== undefined ? parseFloat(v).toFixed(3) : '—'; }
  function esc(s) { return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }

  return { renderAll };
})();
