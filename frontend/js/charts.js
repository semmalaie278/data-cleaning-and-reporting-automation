/**
 * charts.js — Renders Plotly charts from API response JSON
 */

const ChartsModule = (() => {
  const container = document.getElementById('chartsContainer');

  const CHART_META = {
    histograms:         { title: 'Distributions', icon: 'bi-bar-chart-fill', color: 'purple' },
    boxplots:           { title: 'Box Plots — Outliers',  icon: 'bi-layout-sidebar-inset', color: 'cyan' },
    correlation_heatmap:{ title: 'Correlation Heatmap',   icon: 'bi-grid-3x3-gap-fill', color: 'amber' },
    line_chart:         { title: 'Trends / Time Series',  icon: 'bi-graph-up', color: 'green' },
    scatter:            { title: 'Scatter Plot',           icon: 'bi-scatter-chart', color: 'pink' },
  };

  function renderAll(charts) {
    container.innerHTML = '';
    if (!charts || Object.keys(charts).length === 0) {
      container.innerHTML = '<div class="text-muted-custom text-center py-5">No charts could be generated for this dataset.</div>';
      return;
    }

    // Render bar charts in a 2-column grid
    if (charts.bar_charts && charts.bar_charts.length > 0) {
      const row = document.createElement('div');
      row.className = 'row g-4 mb-2';
      charts.bar_charts.forEach((chartJson, i) => {
        const col = document.createElement('div');
        col.className = 'col-md-6';
        col.innerHTML = buildChartCard(`bar_chart_${i}`, 'Bar Chart', 'bi-bar-chart', 'purple');
        row.appendChild(col);
      });
      container.appendChild(row);
      charts.bar_charts.forEach((chartJson, i) => renderChart(`bar_chart_${i}`, chartJson));
    }

    // Pie charts
    if (charts.pie_charts && charts.pie_charts.length > 0) {
      const row = document.createElement('div');
      row.className = 'row g-4 mb-2';
      charts.pie_charts.forEach((chartJson, i) => {
        const col = document.createElement('div');
        col.className = 'col-md-6';
        col.innerHTML = buildChartCard(`pie_chart_${i}`, 'Pie Chart', 'bi-pie-chart-fill', 'cyan');
        row.appendChild(col);
      });
      container.appendChild(row);
      charts.pie_charts.forEach((chartJson, i) => renderChart(`pie_chart_${i}`, chartJson));
    }

    // Histograms — full width
    if (charts.histograms) {
      const div = document.createElement('div');
      div.className = 'mb-2';
      div.innerHTML = buildChartCard('chart_histograms', 'Distributions', 'bi-bar-chart-fill', 'purple');
      container.appendChild(div);
      renderChart('chart_histograms', charts.histograms);
    }

    // Box plots — full width
    if (charts.boxplots) {
      const div = document.createElement('div');
      div.className = 'mb-2';
      div.innerHTML = buildChartCard('chart_boxplots', 'Box Plots — Outlier View', 'bi-layout-sidebar-inset', 'cyan');
      container.appendChild(div);
      renderChart('chart_boxplots', charts.boxplots);
    }

    // Scatter + Line side by side
    if (charts.scatter || charts.line_chart) {
      const row = document.createElement('div');
      row.className = 'row g-4 mb-2';
      if (charts.scatter) {
        const col = document.createElement('div');
        col.className = charts.line_chart ? 'col-lg-6' : 'col-12';
        col.innerHTML = buildChartCard('chart_scatter', 'Scatter Plot', 'bi-diagram-3-fill', 'green');
        row.appendChild(col);
      }
      if (charts.line_chart) {
        const col = document.createElement('div');
        col.className = charts.scatter ? 'col-lg-6' : 'col-12';
        col.innerHTML = buildChartCard('chart_line', 'Trends / Time Series', 'bi-graph-up', 'amber');
        row.appendChild(col);
      }
      container.appendChild(row);
      if (charts.scatter) renderChart('chart_scatter', charts.scatter);
      if (charts.line_chart) renderChart('chart_line', charts.line_chart);
    }

    // Correlation heatmap — full width
    if (charts.correlation_heatmap) {
      const div = document.createElement('div');
      div.className = 'mb-2';
      div.innerHTML = buildChartCard('chart_corr', 'Correlation Heatmap', 'bi-grid-3x3-gap-fill', 'pink');
      container.appendChild(div);
      renderChart('chart_corr', charts.correlation_heatmap);
    }
  }

  function buildChartCard(id, title, icon, color) {
    return `
      <div class="chart-card">
        <div class="chart-header">
          <span class="chart-title text-${color}"><i class="bi ${icon} me-2"></i>${title}</span>
          <button class="btn-chart-dl" onclick="ChartsModule.downloadChart('${id}')">
            <i class="bi bi-download"></i> PNG
          </button>
        </div>
        <div id="${id}" style="min-height:350px;"></div>
      </div>`;
  }

  function renderChart(id, chartJson) {
    try {
      const spec = typeof chartJson === 'string' ? JSON.parse(chartJson) : chartJson;
      const config = {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ['sendDataToCloud', 'lasso2d'],
        displaylogo: false,
        toImageButtonOptions: { format: 'png', scale: 2 },
      };
      Plotly.react(id, spec.data, spec.layout, config);
    } catch (e) {
      document.getElementById(id).innerHTML =
        '<div class="text-muted-custom text-center py-4">Could not render chart.</div>';
    }
  }

  function downloadChart(id) {
    Plotly.downloadImage(id, {
      format: 'png', width: 1200, height: 600, scale: 2,
      filename: `datacleaner_${id}_${Date.now()}`,
    });
  }

  return { renderAll, downloadChart };
})();
