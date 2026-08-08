// ===========================================================
// DataViz Pro — global UI interactions (vanilla JS only)
// ===========================================================

document.addEventListener('DOMContentLoaded', () => {
  // Sidebar toggle (mobile)
  const hamburger = document.getElementById('hamburger');
  const sidebar = document.getElementById('sidebar');
  if (hamburger && sidebar) {
    hamburger.addEventListener('click', () => sidebar.classList.toggle('open'));
  }

  // Dark / light mode toggle
  const darkToggle = document.getElementById('dark-toggle');
  if (darkToggle) {
    darkToggle.addEventListener('click', () => {
      const html = document.documentElement;
      const current = html.getAttribute('data-theme');
      const next = current === 'dark' ? 'light' : 'dark';
      html.setAttribute('data-theme', next);
      const icon = document.getElementById('theme-icon');
      if (icon) icon.textContent = next === 'dark' ? '🌙' : '☀️';
      // Persist via settings form (best effort, fire-and-forget)
      fetch('/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ theme: next, accent: getComputedStyle(html).getPropertyValue('--accent').trim() || '#8b5cf6', animation_speed: 'normal', chart_colors: 'purple' })
      }).catch(() => {});
    });
  }

  // Global search
  const searchInput = document.getElementById('global-search');
  const searchResults = document.getElementById('search-results');
  if (searchInput && searchResults) {
    let debounceTimer;
    searchInput.addEventListener('input', () => {
      clearTimeout(debounceTimer);
      const q = searchInput.value.trim();
      if (!q) { searchResults.classList.remove('open'); return; }
      debounceTimer = setTimeout(async () => {
        try {
          const res = await fetch('/api/search?q=' + encodeURIComponent(q));
          const items = await res.json();
          if (items.length === 0) {
            searchResults.innerHTML = '<a style="color:var(--text-muted)">No matches</a>';
          } else {
            searchResults.innerHTML = items.map(i => `<a href="${i.url}">${i.label}</a>`).join('');
          }
          searchResults.classList.add('open');
        } catch (e) { /* ignore */ }
      }, 200);
    });
    document.addEventListener('click', (e) => {
      if (!searchResults.contains(e.target) && e.target !== searchInput) {
        searchResults.classList.remove('open');
      }
    });
  }

  // Close column-toggle menu when clicking elsewhere
  document.addEventListener('click', (e) => {
    const menu = document.getElementById('col-toggle-menu');
    const btn = document.getElementById('col-toggle-btn');
    if (menu && btn && !menu.contains(e.target) && e.target !== btn) {
      menu.classList.remove('open');
    }
  });
});
