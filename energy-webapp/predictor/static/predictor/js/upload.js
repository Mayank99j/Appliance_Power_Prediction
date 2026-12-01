/**
 * Upload management module for drag-and-drop, sample demo, and prediction workflow.
 */

import { postPredict, downloadUrl } from './api.js';
import {
  showFatalErrors,
  hideFatalErrors,
  renderValidationChips,
  renderSummaryCards,
  renderAccuracyPanel,
  showResultsContainer,
  setLoadingState
} from './render.js';
import {
  renderTimeseriesChart,
  renderHourlyProfileChart,
  renderHistogramChart,
  renderScatterChart
} from './charts.js';
import { renderExplanations } from './explain.js';
import { initPredictionsTable } from './table.js';

let latestPredictionResult = null;

export function setupUploadHandlers() {
  const dropzone = document.getElementById('upload-dropzone');
  const fileInput = document.getElementById('file-input');
  const chooseBtn = document.getElementById('btn-choose-file');
  const downloadTemplateBtn = document.getElementById('btn-download-template');
  const guideDownloadBtn = document.getElementById('btn-guide-download-template');
  const trySampleBtn = document.getElementById('btn-try-sample');

  if (chooseBtn && fileInput) {
    chooseBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      fileInput.click();
    });
  }

  if (dropzone && fileInput) {
    dropzone.addEventListener('click', () => {
      fileInput.click();
    });

    dropzone.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        fileInput.click();
      }
    });

    ['dragenter', 'dragover'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add('dragover');
      });
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove('dragover');
      });
    });

    dropzone.addEventListener('drop', (e) => {
      const files = e.dataTransfer.files;
      if (files && files.length > 0) {
        handleFileUpload(files[0]);
      }
    });

    fileInput.addEventListener('change', () => {
      if (fileInput.files && fileInput.files.length > 0) {
        handleFileUpload(fileInput.files[0]);
      }
    });
  }

  if (downloadTemplateBtn) {
    downloadTemplateBtn.addEventListener('click', () => {
      downloadUrl('/api/template/', 'template.csv');
    });
  }

  if (guideDownloadBtn) {
    guideDownloadBtn.addEventListener('click', () => {
      downloadUrl('/api/template/', 'template.csv');
    });
  }

  if (trySampleBtn) {
    trySampleBtn.addEventListener('click', async () => {
      setLoadingState(true);
      hideFatalErrors();
      try {
        const resp = await fetch('/api/sample/');
        if (!resp.ok) throw new Error('Failed to download sample file from server.');
        const blob = await resp.blob();
        const sampleFile = new File([blob], 'sample_test_period.csv', { type: 'text/csv' });
        await handleFileUpload(sampleFile);
      } catch (err) {
        setLoadingState(false);
        showFatalErrors([err.message || 'Error loading sample test period file.']);
      }
    });
  }

  // Collapsible more charts toggle
  const toggleMoreBtn = document.getElementById('btn-toggle-more-charts');
  const moreChartsBody = document.getElementById('more-charts-body');
  const moreArrow = document.getElementById('more-charts-arrow');
  if (toggleMoreBtn && moreChartsBody) {
    toggleMoreBtn.addEventListener('click', () => {
      const isExpanded = moreChartsBody.classList.contains('expanded');
      if (isExpanded) {
        moreChartsBody.classList.remove('expanded');
        toggleMoreBtn.setAttribute('aria-expanded', 'false');
        if (moreArrow) moreArrow.textContent = '▼';
      } else {
        moreChartsBody.classList.add('expanded');
        toggleMoreBtn.setAttribute('aria-expanded', 'true');
        if (moreArrow) moreArrow.textContent = '▲';
      }
    });
  }
}

export async function handleFileUpload(file) {
  if (!file) return;

  hideFatalErrors();
  setLoadingState(true);

  try {
    const res = await postPredict(file);
    setLoadingState(false);

    if (!res.ok) {
      const errors = res.data.errors || ['An error occurred while evaluating the file.'];
      showFatalErrors(errors);
      return;
    }

    const payload = res.data;
    latestPredictionResult = payload;

    // Render validation summary
    renderValidationChips(payload.validation);

    // Render summary metric cards
    renderSummaryCards(payload.summary);

    // Render accuracy panel if actuals present
    renderAccuracyPanel(payload.metrics, payload.validation.has_actuals);

    // Render timeseries line chart
    renderTimeseriesChart('chart-timeseries', payload.charts.timeseries);

    // Render hourly profile bar chart
    renderHourlyProfileChart('chart-hourly', payload.charts.hourly_profile);

    // Render prediction histogram
    renderHistogramChart(
      'chart-pred-hist',
      payload.charts.prediction_histogram,
      'Predicted (Wh)',
      '#FFC928'
    );

    // Conditional scatter and residual histogram
    const scatterCard = document.getElementById('card-scatter');
    const resCard = document.getElementById('card-residual-hist');
    if (payload.validation.has_actuals && payload.charts.scatter) {
      if (scatterCard) scatterCard.style.display = 'block';
      if (resCard) resCard.style.display = 'block';
      renderScatterChart('chart-scatter', payload.charts.scatter);
      renderHistogramChart(
        'chart-res-hist',
        payload.charts.residual_histogram,
        'Residuals (Wh)',
        '#1C1D20'
      );
    } else {
      if (scatterCard) scatterCard.style.display = 'none';
      if (resCard) resCard.style.display = 'none';
    }

    // Explanation callback for row selection
    const onRowSelect = (rowItem) => {
      if (!latestPredictionResult || !latestPredictionResult.explanations) return;
      const exps = latestPredictionResult.explanations;
      // Explanations are capped at 5000 rows
      const rowIndex0 = rowItem.row - 1;
      const rowContributions = exps.rows[rowIndex0] || [];
      renderExplanations(
        exps.group_names,
        exps.intercept,
        rowContributions,
        rowItem.row,
        rowItem.date
      );
    };

    // Initialize predictions data table
    initPredictionsTable(payload.predictions, payload.validation.has_actuals, onRowSelect);

    // Initial explanation for first row
    if (payload.predictions && payload.predictions.length > 0) {
      onRowSelect(payload.predictions[0]);
    }

    // Reveal results
    showResultsContainer();

  } catch (err) {
    setLoadingState(false);
    showFatalErrors([err.message || 'An unexpected error occurred during prediction.']);
  }
}
