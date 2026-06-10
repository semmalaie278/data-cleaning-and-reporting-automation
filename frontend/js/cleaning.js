/**
 * cleaning.js — Sends cleaning options to the API and handles the response
 */

const CleaningModule = (() => {
  let cleaningReport = null;

  function getOptions() {
    return {
      missing_strategy:    document.getElementById('optMissingStrategy').value,
      remove_duplicates:   document.getElementById('optDuplicates').checked,
      standardize_text:    document.getElementById('optStandardize').checked,
      convert_dtypes:      document.getElementById('optDtypes').checked,
      remove_outliers:     document.getElementById('optOutliers').checked,
      normalize:           document.getElementById('optNormalize').checked,
      normalize_method:    document.getElementById('optNormalizeMethod').value,
      encode_categoricals: document.getElementById('optEncode').checked,
      format_dates:        document.getElementById('optDates').checked,
    };
  }

  async function runCleaning() {
    const sessionId = Main.getSessionId();
    if (!sessionId) {
      Main.showToast('Please upload a file first.', 'warning');
      return;
    }

    const spinner = document.getElementById('cleanSpinner');
    const btn     = document.getElementById('btnRunCleaning');
    btn.disabled  = true;
    spinner.classList.remove('d-none');
    Main.setStatus('processing', 'Cleaning…');

    // Show loading overlay with steps
    Main.showLoading('Cleaning & Preprocessing Data…', [
      'Handling missing values',
      'Removing duplicates',
      'Standardizing text',
      'Converting data types',
      'Detecting outliers',
      'Preprocessing columns',
    ]);

    try {
      const resp = await fetch('/api/clean', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, options: getOptions() }),
      });

      const data = await resp.json();
      Main.hideLoading();

      if (!resp.ok) {
        Main.showToast(data.error || 'Cleaning failed.', 'error');
        Main.setStatus('error', 'Error');
        return;
      }

      cleaningReport = data.cleaning_report;
      Main.showToast('Data cleaned successfully!', 'success');
      Main.setStatus('ready', 'Cleaned');

      // Now fetch report
      await fetchReport(sessionId, data.preview, cleaningReport);

    } catch (err) {
      Main.hideLoading();
      Main.showToast('Network error: ' + err.message, 'error');
      Main.setStatus('error', 'Error');
    } finally {
      btn.disabled = false;
      spinner.classList.add('d-none');
    }
  }

  async function fetchReport(sessionId, preview, cleaning) {
    Main.showLoading('Generating Analysis Report…', [
      'Computing statistics',
      'Building correlation matrix',
      'Generating insights',
      'Creating visualizations',
    ]);

    try {
      const resp = await fetch('/api/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId }),
      });

      const data = await resp.json();
      Main.hideLoading();

      if (!resp.ok) {
        Main.showToast(data.error || 'Report generation failed.', 'error');
        return;
      }

      // Populate results
      ReportModule.renderAll(data.report, cleaning, preview);
      ChartsModule.renderAll(data.charts);

      // Navigate to step 3
      Main.goToStep(3);

    } catch (err) {
      Main.hideLoading();
      Main.showToast('Report error: ' + err.message, 'error');
    }
  }

  function getReport() { return cleaningReport; }

  return { runCleaning, getOptions, getReport };
})();

// Wire normalize toggle to show/hide method row
document.addEventListener('DOMContentLoaded', () => {
  const optNorm = document.getElementById('optNormalize');
  const normRow = document.getElementById('normalizeMethodRow');
  optNorm.addEventListener('change', () => {
    normRow.classList.toggle('d-none', !optNorm.checked);
  });
});
