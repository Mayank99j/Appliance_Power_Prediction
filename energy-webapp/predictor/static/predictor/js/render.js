/**
 * Render module for energy-webapp.
 * Strictly adheres to security rule: uses textContent for all dynamic text, never innerHTML.
 */

export function showFatalErrors(errors) {
  const box = document.getElementById('fatal-alert-box');
  const list = document.getElementById('fatal-error-list');
  list.replaceChildren();

  for (const err of errors) {
    const li = document.createElement('li');
    li.textContent = err;
    list.appendChild(li);
  }
  box.style.display = 'block';

  // Hide validation bar & results
  document.getElementById('validation-bar').style.display = 'none';
  document.getElementById('results-container').style.display = 'none';
}

export function hideFatalErrors() {
  const box = document.getElementById('fatal-alert-box');
  box.style.display = 'none';
  const list = document.getElementById('fatal-error-list');
  list.replaceChildren();
}

export function renderValidationChips(validation) {
  const bar = document.getElementById('validation-bar');
  const container = document.getElementById('validation-chips');
  container.replaceChildren();

  // 1. Columns chip
  const colChip = document.createElement('div');
  colChip.className = 'chip chip-pass';
  colChip.textContent = `✓ All 26 columns found`;
  container.appendChild(colChip);

  // 2. Rows predicted chip
  const rowsChip = document.createElement('div');
  rowsChip.className = 'chip chip-pass';
  rowsChip.textContent = `✓ ${validation.rows_predicted.toLocaleString()} rows predicted`;
  container.appendChild(rowsChip);

  // 3. Skipped rows chip if any
  if (validation.rows_skipped > 0) {
    const skipChip = document.createElement('div');
    skipChip.className = 'chip chip-warning';
    skipChip.textContent = `⚠ ${validation.rows_skipped.toLocaleString()} rows skipped due to invalid values`;
    container.appendChild(skipChip);
  }

  // 4. Warning chips
  if (validation.warnings && validation.warnings.length > 0) {
    for (const warn of validation.warnings) {
      const wChip = document.createElement('div');
      wChip.className = 'chip chip-warning';
      wChip.textContent = `⚠ ${warn}`;
      container.appendChild(wChip);
    }
  }

  bar.style.display = 'flex';
}

export function renderSummaryCards(summary) {
  document.getElementById('val-rows-predicted').textContent = summary.rows_predicted.toLocaleString();
  document.getElementById('val-mean-prediction').textContent = summary.mean.toFixed(1);
  document.getElementById('val-peak-prediction').textContent = summary.peak.toFixed(1);
  document.getElementById('val-error-band').textContent = `± ${summary.error_band.toFixed(1)}`;
}

export function renderAccuracyPanel(metrics, hasActuals) {
  const card = document.getElementById('accuracy-card');
  const legendActual = document.getElementById('legend-actual-item');
  const legendHourlyActual = document.getElementById('legend-hourly-actual');

  if (!hasActuals || !metrics) {
    card.style.display = 'none';
    if (legendActual) legendActual.style.display = 'none';
    if (legendHourlyActual) legendHourlyActual.style.display = 'none';
    return;
  }

  card.style.display = 'flex';
  if (legendActual) legendActual.style.display = 'inline-flex';
  if (legendHourlyActual) legendHourlyActual.style.display = 'inline-flex';

  const m = metrics.model;
  const d = metrics.dummy;

  document.getElementById('metric-r2').textContent = m.R2.toFixed(3);
  document.getElementById('dummy-r2').textContent = d.R2.toFixed(3);

  document.getElementById('metric-rmse').textContent = m.RMSE.toFixed(2);
  document.getElementById('dummy-rmse').textContent = d.RMSE.toFixed(2);

  document.getElementById('metric-mae').textContent = m.MAE.toFixed(2);
  document.getElementById('dummy-mae').textContent = d.MAE.toFixed(2);
}

export function showResultsContainer() {
  document.getElementById('results-container').style.display = 'block';
}

export function hideResultsContainer() {
  document.getElementById('results-container').style.display = 'none';
}

export function setLoadingState(isLoading) {
  const spinner = document.getElementById('loading-spinner');
  spinner.style.display = isLoading ? 'flex' : 'none';
}
