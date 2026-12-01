/**
 * API communication module for energy-webapp.
 * Handles HTTP requests, CSRF token extraction, and file uploads.
 */

export function getCsrfToken() {
  const cookies = document.cookie.split(';');
  for (let cookie of cookies) {
    const [name, val] = cookie.trim().split('=');
    if (name === 'csrftoken') {
      return decodeURIComponent(val);
    }
  }
  return '';
}

export async function fetchHealth() {
  const resp = await fetch('/api/health/');
  if (!resp.ok) {
    throw new Error(`Health check failed with status ${resp.status}`);
  }
  return await resp.json();
}

export async function fetchMeta() {
  const resp = await fetch('/api/meta/');
  if (!resp.ok) {
    throw new Error(`Failed to fetch metadata (status ${resp.status})`);
  }
  return await resp.json();
}

export async function fetchComparison() {
  const resp = await fetch('/api/comparison/');
  if (!resp.ok) {
    throw new Error(`Failed to fetch comparison data (status ${resp.status})`);
  }
  return await resp.json();
}

export async function postPredict(file) {
  const formData = new FormData();
  formData.append('file', file);

  const csrfToken = getCsrfToken();
  const resp = await fetch('/api/predict/', {
    method: 'POST',
    headers: {
      'X-CSRFToken': csrfToken
    },
    body: formData
  });

  const data = await resp.json();
  return {
    status: resp.status,
    ok: resp.ok,
    data: data
  };
}

export function downloadUrl(url, filename) {
  const a = document.createElement('a');
  a.href = url;
  a.download = filename || '';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}
