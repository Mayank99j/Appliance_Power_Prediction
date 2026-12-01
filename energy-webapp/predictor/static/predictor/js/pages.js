/**
 * Documentation, Model Card, and Project Insights screen renderer.
 * Strictly renders all server-derived text with textContent.
 */

import { fetchMeta, fetchComparison } from './api.js';

let metaCache = null;
let comparisonCache = null;
let activeSplit = 'chrono';

export async function loadDataGuide() {
  if (!metaCache) {
    metaCache = await fetchMeta();
  }
  const dict = metaCache.data_dictionary;
  const tbody = document.getElementById('data-dict-tbody');
  tbody.replaceChildren();

  for (const [colName, info] of Object.entries(dict)) {
    const tr = document.createElement('tr');

    const tdCol = document.createElement('td');
    const code = document.createElement('code');
    code.textContent = colName;
    code.style.fontWeight = '700';
    tdCol.appendChild(code);
    tr.appendChild(tdCol);

    const tdMeaning = document.createElement('td');
    tdMeaning.textContent = info.meaning;
    tr.appendChild(tdMeaning);

    const tdUnit = document.createElement('td');
    tdUnit.textContent = info.unit;
    tr.appendChild(tdUnit);

    const tdMin = document.createElement('td');
    tdMin.textContent = info.train_min !== null ? String(info.train_min) : '-';
    tr.appendChild(tdMin);

    const tdMax = document.createElement('td');
    tdMax.textContent = info.train_max !== null ? String(info.train_max) : '-';
    tr.appendChild(tdMax);

    const tdReq = document.createElement('td');
    const chip = document.createElement('span');
    chip.className = info.required ? 'chip chip-pass' : 'chip chip-warning';
    chip.style.padding = '4px 10px';
    chip.style.fontSize = '0.75rem';
    chip.textContent = info.required ? 'Required' : 'Optional';
    tdReq.appendChild(chip);
    tr.appendChild(tdReq);

    tbody.appendChild(tr);
  }
}

export async function loadModelCard() {
  if (!metaCache) {
    metaCache = await fetchMeta();
  }
  const mc = metaCache.model_card;
  const win = metaCache.windows;

  document.getElementById('mc-pipeline-desc').textContent = mc.pipeline_description;
  document.getElementById('mc-selection-rule').textContent = mc.selection_rule;

  document.getElementById('mc-train-window').textContent =
    `${win.train.start} to ${win.train.end} (${win.train.rows.toLocaleString()} rows)`;
  document.getElementById('mc-test-window').textContent =
    `${win.test.start} to ${win.test.end} (${win.test.rows.toLocaleString()} rows)`;

  // Limitations list
  const limList = document.getElementById('mc-limitations-list');
  limList.replaceChildren();
  for (const lim of metaCache.limitations) {
    const li = document.createElement('li');
    li.textContent = lim;
    limList.appendChild(li);
  }

  // Future recommendations list
  const futList = document.getElementById('mc-future-list');
  futList.replaceChildren();
  for (const item of metaCache.future_scope) {
    const li = document.createElement('li');
    li.textContent = item;
    futList.appendChild(li);
  }
}

export async function loadProjectInsights() {
  if (!comparisonCache) {
    comparisonCache = await fetchComparison();
  }

  renderComparisonTable();

  // Leakage table
  const leakage = comparisonCache.leakage;
  document.getElementById('leakage-comment').textContent = leakage.comment;
  const leakTbody = document.getElementById('leakage-tbody');
  leakTbody.replaceChildren();

  for (const row of leakage.rows) {
    const tr = document.createElement('tr');

    const tdModel = document.createElement('td');
    tdModel.textContent = row.model;
    tdModel.className = 'accuracy-metric-name';
    tr.appendChild(tdModel);

    const tdRand = document.createElement('td');
    tdRand.textContent = row.random_rows_r2.toFixed(3);
    tdRand.className = 'accuracy-dummy-val';
    tr.appendChild(tdRand);

    const tdDays = document.createElement('td');
    tdDays.textContent = row.whole_days_r2.toFixed(3);
    tdDays.className = 'accuracy-dummy-val';
    tr.appendChild(tdDays);

    const tdFut = document.createElement('td');
    tdFut.textContent = row.future_r2.toFixed(3);
    tdFut.className = 'accuracy-model-val';
    tr.appendChild(tdFut);

    leakTbody.appendChild(tr);
  }

  // Workflow table
  const wfTbody = document.getElementById('workflow-tbody');
  wfTbody.replaceChildren();

  for (const item of comparisonCache.workflow) {
    const tr = document.createElement('tr');

    const tdNb = document.createElement('td');
    const code = document.createElement('code');
    code.textContent = item.notebook;
    code.style.fontWeight = '700';
    tdNb.appendChild(code);
    tr.appendChild(tdNb);

    const tdTitle = document.createElement('td');
    tdTitle.textContent = item.title;
    tdTitle.style.fontWeight = '600';
    tr.appendChild(tdTitle);

    const tdRes = document.createElement('td');
    tdRes.textContent = item.result;
    tr.appendChild(tdRes);

    wfTbody.appendChild(tr);
  }

  // Figures gallery
  const gallery = document.getElementById('figures-gallery');
  gallery.replaceChildren();

  for (const fig of comparisonCache.figures) {
    const figEl = document.createElement('figure');
    figEl.className = 'card card-sm';
    figEl.style.display = 'flex';
    figEl.style.flexDirection = 'column';

    const img = document.createElement('img');
    img.src = fig.url;
    img.alt = fig.filename;
    img.loading = 'lazy';
    img.style.width = '100%';
    img.style.height = 'auto';
    img.style.borderRadius = '14px';
    img.style.marginBottom = '12px';
    img.style.border = '1px solid #DDE1DA';
    figEl.appendChild(img);

    const figcap = document.createElement('figcaption');
    figcap.style.fontSize = '0.8125rem';
    figcap.style.color = '#5C6066';
    figcap.style.lineHeight = '1.4';
    figcap.textContent = fig.caption;
    figEl.appendChild(figcap);

    gallery.appendChild(figEl);
  }
}

function renderComparisonTable() {
  if (!comparisonCache || !comparisonCache.models) return;
  const tbody = document.getElementById('comparison-tbody');
  tbody.replaceChildren();

  const filtered = comparisonCache.models.filter(m => m.split === activeSplit);

  for (const item of filtered) {
    const tr = document.createElement('tr');
    if (item.model.includes('Ridge') && item.model.includes('hour one-hot')) {
      tr.style.backgroundColor = '#FFF8DC';
      tr.style.fontWeight = '700';
    }

    const tdName = document.createElement('td');
    tdName.textContent = item.model;
    tr.appendChild(tdName);

    const tdSplit = document.createElement('td');
    tdSplit.textContent = item.split;
    tr.appendChild(tdSplit);

    const tdCv = document.createElement('td');
    tdCv.textContent = item.cv_RMSE !== undefined && item.cv_RMSE !== null ? Number(item.cv_RMSE).toFixed(2) : '-';
    tr.appendChild(tdCv);

    const tdTrainR2 = document.createElement('td');
    tdTrainR2.textContent = item.train_R2 !== undefined && item.train_R2 !== null ? Number(item.train_R2).toFixed(4) : '-';
    tr.appendChild(tdTrainR2);

    const tdTestR2 = document.createElement('td');
    tdTestR2.textContent = item.test_R2 !== undefined && item.test_R2 !== null ? Number(item.test_R2).toFixed(4) : '-';
    tr.appendChild(tdTestR2);

    const tdTestRmse = document.createElement('td');
    tdTestRmse.textContent = item.test_RMSE !== undefined && item.test_RMSE !== null ? Number(item.test_RMSE).toFixed(2) : '-';
    tr.appendChild(tdTestRmse);

    const tdTestMae = document.createElement('td');
    tdTestMae.textContent = item.test_MAE !== undefined && item.test_MAE !== null ? Number(item.test_MAE).toFixed(2) : '-';
    tr.appendChild(tdTestMae);

    tbody.appendChild(tr);
  }
}

export function setupInsightsToggles() {
  const btnChrono = document.getElementById('btn-toggle-chrono');
  const btnRandom = document.getElementById('btn-toggle-random');

  if (btnChrono && btnRandom) {
    btnChrono.addEventListener('click', () => {
      activeSplit = 'chrono';
      btnChrono.className = 'btn btn-sm btn-primary';
      btnRandom.className = 'btn btn-sm btn-graphite';
      renderComparisonTable();
    });

    btnRandom.addEventListener('click', () => {
      activeSplit = 'random';
      btnRandom.className = 'btn btn-sm btn-primary';
      btnChrono.className = 'btn btn-sm btn-graphite';
      renderComparisonTable();
    });
  }
}
