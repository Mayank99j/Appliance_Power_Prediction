/**
 * Predictions Table module with search, sort, pagination, and secure CSV export.
 * Strictly uses textContent for all table cell rendering.
 */

let tableState = {
  data: [],
  filteredData: [],
  hasActuals: false,
  page: 1,
  pageSize: 10,
  sortCol: 'row',
  sortAsc: true,
  searchQuery: '',
  selectedRowId: null,
  onRowSelectCallback: null
};

export function initPredictionsTable(predictions, hasActuals, onRowSelect) {
  tableState.data = predictions || [];
  tableState.hasActuals = hasActuals;
  tableState.page = 1;
  tableState.sortCol = 'row';
  tableState.sortAsc = true;
  tableState.searchQuery = '';
  tableState.selectedRowId = predictions && predictions.length > 0 ? predictions[0].row : null;
  tableState.onRowSelectCallback = onRowSelect;

  // Toggle header visibility for Actual and Error
  const thActual = document.getElementById('th-actual');
  const thError = document.getElementById('th-error');
  if (thActual) thActual.style.display = hasActuals ? '' : 'none';
  if (thError) thError.style.display = hasActuals ? '' : 'none';

  applyFiltersAndRender();
}

function applyFiltersAndRender() {
  let list = [...tableState.data];

  // 1. Search Filter
  if (tableState.searchQuery.trim() !== '') {
    const q = tableState.searchQuery.trim().toLowerCase();
    list = list.filter(item => {
      return (
        String(item.row).includes(q) ||
        String(item.date).toLowerCase().includes(q) ||
        String(item.predicted_wh).includes(q) ||
        (item.actual_wh !== null && item.actual_wh !== undefined && String(item.actual_wh).includes(q))
      );
    });
  }

  // 2. Sorting
  list.sort((a, b) => {
    let valA = a[tableState.sortCol];
    let valB = b[tableState.sortCol];

    if (valA === undefined || valA === null) valA = '';
    if (valB === undefined || valB === null) valB = '';

    if (typeof valA === 'number' && typeof valB === 'number') {
      return tableState.sortAsc ? valA - valB : valB - valA;
    }
    const cmp = String(valA).localeCompare(String(valB));
    return tableState.sortAsc ? cmp : -cmp;
  });

  tableState.filteredData = list;
  renderTablePage();
}

function renderTablePage() {
  const tbody = document.getElementById('predictions-tbody');
  tbody.replaceChildren();

  const total = tableState.filteredData.length;
  const totalPages = Math.ceil(total / tableState.pageSize) || 1;
  if (tableState.page > totalPages) tableState.page = totalPages;
  if (tableState.page < 1) tableState.page = 1;

  const startIdx = (tableState.page - 1) * tableState.pageSize;
  const endIdx = Math.min(startIdx + tableState.pageSize, total);
  const pageRows = tableState.filteredData.slice(startIdx, endIdx);

  for (const item of pageRows) {
    const tr = document.createElement('tr');
    if (item.row === tableState.selectedRowId) {
      tr.className = 'selected-row';
    }

    // Row click handler
    tr.addEventListener('click', () => {
      tableState.selectedRowId = item.row;
      // Re-highlight rows
      for (const rowEl of tbody.children) {
        rowEl.classList.remove('selected-row');
      }
      tr.classList.add('selected-row');

      if (tableState.onRowSelectCallback) {
        tableState.onRowSelectCallback(item);
      }
    });

    // TD: Row
    const tdRow = document.createElement('td');
    tdRow.textContent = String(item.row);
    tr.appendChild(tdRow);

    // TD: Date
    const tdDate = document.createElement('td');
    tdDate.textContent = String(item.date);
    tr.appendChild(tdDate);

    // TD: Predicted (Wh)
    const tdPred = document.createElement('td');
    tdPred.textContent = item.predicted_wh.toFixed(1);
    tdPred.style.fontWeight = '700';
    tr.appendChild(tdPred);

    // TD: Actual (Wh) if present
    if (tableState.hasActuals) {
      const tdAct = document.createElement('td');
      tdAct.textContent = item.actual_wh !== null && item.actual_wh !== undefined ? item.actual_wh.toFixed(1) : '-';
      tr.appendChild(tdAct);

      const tdErr = document.createElement('td');
      if (item.error !== null && item.error !== undefined) {
        tdErr.textContent = item.error.toFixed(1);
      } else {
        tdErr.textContent = '-';
      }
      tr.appendChild(tdErr);
    }

    tbody.appendChild(tr);
  }

  // Update footer text and buttons
  const infoEl = document.getElementById('table-pagination-info');
  if (total === 0) {
    infoEl.textContent = 'No matching rows found.';
  } else {
    infoEl.textContent = `Showing ${startIdx + 1} to ${endIdx} of ${total.toLocaleString()} · click a row to explain it`;
  }

  const prevBtn = document.getElementById('btn-page-prev');
  const nextBtn = document.getElementById('btn-page-next');
  if (prevBtn) prevBtn.disabled = tableState.page <= 1;
  if (nextBtn) nextBtn.disabled = tableState.page >= totalPages;
}

export function setupTableEvents() {
  const searchInput = document.getElementById('table-search');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      tableState.searchQuery = e.target.value;
      tableState.page = 1;
      applyFiltersAndRender();
    });
  }

  const prevBtn = document.getElementById('btn-page-prev');
  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      if (tableState.page > 1) {
        tableState.page--;
        renderTablePage();
      }
    });
  }

  const nextBtn = document.getElementById('btn-page-next');
  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      const totalPages = Math.ceil(tableState.filteredData.length / tableState.pageSize);
      if (tableState.page < totalPages) {
        tableState.page++;
        renderTablePage();
      }
    });
  }

  // Header Sorting
  const headers = document.querySelectorAll('#predictions-table th[data-sort]');
  headers.forEach(th => {
    th.addEventListener('click', () => {
      const colKey = th.getAttribute('data-sort');
      let mappedCol = 'row';
      if (colKey === 'date') mappedCol = 'date';
      else if (colKey === 'pred') mappedCol = 'predicted_wh';
      else if (colKey === 'act') mappedCol = 'actual_wh';
      else if (colKey === 'err') mappedCol = 'error';

      if (tableState.sortCol === mappedCol) {
        tableState.sortAsc = !tableState.sortAsc;
      } else {
        tableState.sortCol = mappedCol;
        tableState.sortAsc = true;
      }
      applyFiltersAndRender();
    });
  });

  // Download results.csv button
  const downloadBtn = document.getElementById('btn-download-results');
  if (downloadBtn) {
    downloadBtn.addEventListener('click', () => {
      downloadResultsCsv();
    });
  }
}

/**
 * Build CSV string and download results.csv.
 * Strictly neutralises formula injection characters (=, +, -, @).
 */
export function downloadResultsCsv() {
  if (!tableState.data || tableState.data.length === 0) return;

  const hasAct = tableState.hasActuals;
  const headers = hasAct
    ? ['row', 'date', 'predicted_wh', 'actual_wh', 'error']
    : ['row', 'date', 'predicted_wh'];

  function sanitizeCell(val) {
    if (val === null || val === undefined) return '';
    let str = String(val);
    // Neutralise leading =, +, -, @ to prevent spreadsheet formula injection
    if (/^[=+\-@]/.test(str)) {
      str = "'" + str;
    }
    // Escape quotes and wrap in quotes if contains comma or newline
    if (str.includes(',') || str.includes('"') || str.includes('\n')) {
      str = `"${str.replace(/"/g, '""')}"`;
    }
    return str;
  }

  const csvLines = [headers.join(',')];
  for (const item of tableState.data) {
    const rowValues = [
      sanitizeCell(item.row),
      sanitizeCell(item.date),
      sanitizeCell(item.predicted_wh)
    ];
    if (hasAct) {
      rowValues.push(sanitizeCell(item.actual_wh !== null && item.actual_wh !== undefined ? item.actual_wh : ''));
      rowValues.push(sanitizeCell(item.error !== null && item.error !== undefined ? item.error : ''));
    }
    csvLines.push(rowValues.join(','));
  }

  const blob = new Blob([csvLines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'results.csv';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
