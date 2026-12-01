/**
 * Chart management module using Chart.js v4.4.1.
 * Renders timeseries, hourly profile, histograms, and scatter plots.
 */

const chartInstances = {};

function destroyChart(canvasId) {
  if (chartInstances[canvasId]) {
    chartInstances[canvasId].destroy();
    delete chartInstances[canvasId];
  }
}

export function renderTimeseriesChart(canvasId, timeseriesData) {
  destroyChart(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;

  const hasActual = timeseriesData.actual && timeseriesData.actual.length > 0;
  
  // Show first 3 days (up to 432 10-minute intervals) to match screenshot layout
  const sliceLen = Math.min(timeseriesData.dates.length, 432);
  const dates = timeseriesData.dates.slice(0, sliceLen);
  const predicted = timeseriesData.predicted.slice(0, sliceLen);
  const actual = hasActual ? timeseriesData.actual.slice(0, sliceLen) : null;

  const formattedLabels = dates.map(d => {
    // e.g. "2016-04-30 08:20:00" -> "30 Apr 08:20"
    const parts = d.split(' ');
    if (parts.length >= 2) {
      const dateParts = parts[0].split('-');
      const timeParts = parts[1].split(':');
      const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      const mIdx = parseInt(dateParts[1], 10) - 1;
      return `${parseInt(dateParts[2], 10)} ${months[mIdx]} ${timeParts[0]}:${timeParts[1]}`;
    }
    return d;
  });

  const datasets = [];
  if (hasActual && actual) {
    datasets.push({
      label: 'Actual',
      data: actual,
      borderColor: '#1C1D20',
      backgroundColor: 'transparent',
      borderWidth: 1.5,
      tension: 0.1,
      pointRadius: 0,
      pointHoverRadius: 4
    });
  }

  datasets.push({
    label: 'Predicted',
    data: predicted,
    borderColor: '#FFC928',
    backgroundColor: 'transparent',
    borderWidth: 2.2,
    tension: 0.1,
    pointRadius: 0,
    pointHoverRadius: 4
  });

  const ctx = canvas.getContext('2d');
  chartInstances[canvasId] = new window.Chart(ctx, {
    type: 'line',
    data: {
      labels: formattedLabels,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          mode: 'index',
          intersect: false,
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y} Wh`
          }
        }
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            maxTicksLimit: 6,
            font: { size: 11, family: 'Inter' },
            color: '#5C6066'
          }
        },
        y: {
          beginAtZero: true,
          grid: { color: 'rgba(28, 29, 32, 0.06)' },
          ticks: {
            font: { size: 11, family: 'Inter' },
            color: '#5C6066',
            callback: (val) => `${val}`
          }
        }
      }
    }
  });
}

export function renderHourlyProfileChart(canvasId, hourlyData) {
  destroyChart(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;

  const hasActual = hourlyData.actual && hourlyData.actual.length > 0;
  const datasets = [];

  if (hasActual) {
    datasets.push({
      label: 'Actual',
      data: hourlyData.actual,
      backgroundColor: '#1C1D20',
      borderRadius: 4,
      barPercentage: 0.8,
      categoryPercentage: 0.8
    });
  }

  datasets.push({
    label: 'Predicted',
    data: hourlyData.predicted,
    backgroundColor: '#FFC928',
    borderRadius: 4,
    barPercentage: 0.8,
    categoryPercentage: 0.8
  });

  const ctx = canvas.getContext('2d');
  chartInstances[canvasId] = new window.Chart(ctx, {
    type: 'bar',
    data: {
      labels: hourlyData.labels,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y} Wh`
          }
        }
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            font: { size: 11, family: 'Inter' },
            color: '#5C6066'
          }
        },
        y: {
          beginAtZero: true,
          grid: { color: 'rgba(28, 29, 32, 0.06)' },
          ticks: {
            font: { size: 11, family: 'Inter' },
            color: '#5C6066'
          }
        }
      }
    }
  });
}

export function renderHistogramChart(canvasId, histData, label, color) {
  destroyChart(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas || !histData || !histData.labels) return;

  const ctx = canvas.getContext('2d');
  chartInstances[canvasId] = new window.Chart(ctx, {
    type: 'bar',
    data: {
      labels: histData.labels,
      datasets: [{
        label: label,
        data: histData.counts,
        backgroundColor: color,
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `Count: ${ctx.parsed.y}`
          }
        }
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            font: { size: 10, family: 'Inter' },
            color: '#5C6066',
            maxTicksLimit: 8
          }
        },
        y: {
          beginAtZero: true,
          grid: { color: 'rgba(28, 29, 32, 0.06)' },
          ticks: {
            font: { size: 10, family: 'Inter' },
            color: '#5C6066'
          }
        }
      }
    }
  });
}

export function renderScatterChart(canvasId, scatterData) {
  destroyChart(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas || !scatterData) return;

  const points = scatterData.map(pt => ({ x: pt.actual, y: pt.predicted }));
  const ctx = canvas.getContext('2d');

  chartInstances[canvasId] = new window.Chart(ctx, {
    type: 'scatter',
    data: {
      datasets: [{
        label: 'Actual vs Predicted',
        data: points,
        backgroundColor: 'rgba(28, 29, 32, 0.5)',
        borderColor: 'transparent',
        pointRadius: 3
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `Actual: ${ctx.parsed.x} Wh, Pred: ${ctx.parsed.y} Wh`
          }
        }
      },
      scales: {
        x: {
          title: { display: true, text: 'Actual (Wh)', font: { size: 11, family: 'Inter' } },
          grid: { color: 'rgba(28, 29, 32, 0.06)' },
          ticks: { font: { size: 10, family: 'Inter' } }
        },
        y: {
          title: { display: true, text: 'Predicted (Wh)', font: { size: 11, family: 'Inter' } },
          grid: { color: 'rgba(28, 29, 32, 0.06)' },
          ticks: { font: { size: 10, family: 'Inter' } }
        }
      }
    }
  });
}
