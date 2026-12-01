/**
 * Explanation service UI renderer (horizontal contribution bars).
 * Uses textContent exclusively for rendering.
 */

const FRIENDLY_NAMES = {
  "lights": "lights",
  "T1": "T1 (kitchen)",
  "T2": "T2 (living)",
  "T3": "T3 (laundry)",
  "T4": "T4 (office)",
  "T5": "T5 (bath)",
  "T6": "T6 (north out)",
  "T7": "T7 (ironing)",
  "T8": "T8 (teen)",
  "T9": "T9 (parents)",
  "RH_1": "RH_1 (kitchen)",
  "RH_2": "RH_2 (living)",
  "RH_3": "RH_3 (laundry)",
  "RH_4": "RH_4 (office)",
  "RH_5": "RH_5 (bath)",
  "RH_6": "RH_6 (north out)",
  "RH_7": "RH_7 (ironing)",
  "RH_8": "RH_8 (teen)",
  "RH_9": "RH_9 (parents)",
  "T_out": "T_out (outside)",
  "Press_mm_hg": "Pressure",
  "RH_out": "RH_out",
  "Windspeed": "Windspeed",
  "Visibility": "Visibility",
  "Tdewpoint": "Dew point",
  "Time of day": "Time of day",
  "is_weekend": "Weekend"
};

export function renderExplanations(groupNames, intercept, rowContributions, rowIndex, dateStr) {
  const container = document.getElementById('explain-bars-container');
  const tag = document.getElementById('explain-selected-tag');
  
  if (tag) {
    tag.textContent = `Row ${rowIndex} · ${dateStr}`;
  }

  container.replaceChildren();

  if (!rowContributions || rowContributions.length === 0) {
    const emptyMsg = document.createElement('div');
    emptyMsg.textContent = 'No explanation data available for this row.';
    emptyMsg.style.color = '#5C6066';
    container.appendChild(emptyMsg);
    return;
  }

  // Combine names and contributions
  const items = groupNames.map((name, idx) => ({
    name: name,
    friendly: FRIENDLY_NAMES[name] || name,
    val: rowContributions[idx] || 0.0,
    absVal: Math.abs(rowContributions[idx] || 0.0)
  }));

  // Sort by absolute impact and take top 6 most influential factors
  items.sort((a, b) => b.absVal - a.absVal);
  const topItems = items.slice(0, 6);

  // Maximum value for scaling the bar widths
  const maxVal = Math.max(...topItems.map(d => d.absVal), 20.0);

  for (const item of topItems) {
    const rowEl = document.createElement('div');
    rowEl.className = 'explain-row';

    // Label
    const labelEl = document.createElement('div');
    labelEl.className = 'explain-label';
    labelEl.textContent = item.friendly;
    labelEl.title = item.name;

    // Centered zero bar layout
    const barWrapper = document.createElement('div');
    barWrapper.className = 'explain-bar-wrapper';

    // Zero guide line in center
    const zeroLine = document.createElement('div');
    zeroLine.style.position = 'absolute';
    zeroLine.style.left = '50%';
    zeroLine.style.top = '0';
    zeroLine.style.bottom = '0';
    zeroLine.style.width = '1px';
    zeroLine.style.backgroundColor = '#DDE1DA';
    zeroLine.style.zIndex = '1';
    barWrapper.appendChild(zeroLine);

    const barEl = document.createElement('div');
    const widthPct = Math.min((item.absVal / maxVal) * 50, 50);

    if (item.val >= 0) {
      barEl.className = 'explain-bar positive';
      barEl.style.position = 'absolute';
      barEl.style.left = '50%';
      barEl.style.width = `${widthPct}%`;
    } else {
      barEl.className = 'explain-bar negative';
      barEl.style.position = 'absolute';
      barEl.style.right = '50%';
      barEl.style.width = `${widthPct}%`;
    }
    barWrapper.appendChild(barEl);

    // Numeric value
    const valEl = document.createElement('div');
    valEl.className = 'explain-val';
    const sign = item.val > 0 ? '+' : '';
    valEl.textContent = `${sign}${item.val.toFixed(0)}`;
    valEl.style.color = item.val >= 0 ? '#1C1D20' : '#5C6066';

    rowEl.appendChild(labelEl);
    rowEl.appendChild(barWrapper);
    rowEl.appendChild(valEl);

    container.appendChild(rowEl);
  }
}
