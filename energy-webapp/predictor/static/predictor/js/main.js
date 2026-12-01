/**
 * Main application entrypoint.
 * Manages hash routing, navigation tabs, health status, and module initializations.
 */

import { fetchHealth } from './api.js';
import { setupUploadHandlers } from './upload.js';
import { setupTableEvents } from './table.js';
import { loadDataGuide, loadModelCard, loadProjectInsights, setupInsightsToggles } from './pages.js';

const SCREENS = {
  '#predict': {
    navId: 'nav-predict',
    screenId: 'screen-predict',
    loader: null
  },
  '#data-guide': {
    navId: 'nav-data-guide',
    screenId: 'screen-data-guide',
    loader: loadDataGuide
  },
  '#model-card': {
    navId: 'nav-model-card',
    screenId: 'screen-model-card',
    loader: loadModelCard
  },
  '#insights': {
    navId: 'nav-insights',
    screenId: 'screen-insights',
    loader: loadProjectInsights
  }
};

function handleNavigation() {
  const hash = window.location.hash || '#predict';
  const target = SCREENS[hash] || SCREENS['#predict'];

  // Update nav links
  Object.values(SCREENS).forEach(config => {
    const navEl = document.getElementById(config.navId);
    const screenEl = document.getElementById(config.screenId);
    if (navEl) {
      if (config.navId === target.navId) {
        navEl.classList.add('active');
        navEl.setAttribute('aria-selected', 'true');
      } else {
        navEl.classList.remove('active');
        navEl.setAttribute('aria-selected', 'false');
      }
    }
    if (screenEl) {
      if (config.screenId === target.screenId) {
        screenEl.classList.add('active-screen');
      } else {
        screenEl.classList.remove('active-screen');
      }
    }
  });

  // Call page-specific loader
  if (target.loader) {
    target.loader().catch(err => console.error(`Error loading screen ${hash}:`, err));
  }
}

async function initHealthStatus() {
  const statusText = document.getElementById('health-status-text');
  const dot = document.querySelector('.status-dot');

  try {
    const health = await fetchHealth();
    if (health.ok && health.model_loaded) {
      if (statusText) statusText.textContent = 'Model loaded and ready';
      if (dot) dot.style.backgroundColor = '#FFC928';
    } else {
      if (statusText) statusText.textContent = 'Model unavailable';
      if (dot) dot.style.backgroundColor = '#C93B2B';
    }
  } catch (err) {
    if (statusText) statusText.textContent = 'Offline / Connecting';
    if (dot) dot.style.backgroundColor = '#5C6066';
  }
}

document.addEventListener('DOMContentLoaded', () => {
  // Hash routing listener
  window.addEventListener('hashchange', handleNavigation);
  handleNavigation();

  // Initialize event listeners
  setupUploadHandlers();
  setupTableEvents();
  setupInsightsToggles();

  // Initial health check
  initHealthStatus();
});
