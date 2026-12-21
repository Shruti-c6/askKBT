(function () {
    // Scroll reveal animation
    const targets = document.querySelectorAll('.reveal');
    if (targets.length && 'IntersectionObserver' in window) {
        const io = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    io.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });
        targets.forEach((el) => io.observe(el));
    } else {
        targets.forEach((el) => el.classList.add('visible'));
    }

    // Hero Smart Search handler (when present on Home page)
    const searchForm = document.getElementById('hero-search-form');
    const searchInput = document.getElementById('hero-search-input');
    const searchResults = document.getElementById('hero-search-results');

    if (searchForm && searchInput && searchResults) {
        searchForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const q = searchInput.value.trim();
            if (!q) return;
            searchResults.innerHTML = '<div class="small text-muted py-2"><i class="fas fa-spinner fa-spin me-1"></i> Searching KBTCOE knowledge base...</div>';
            searchResults.classList.remove('d-none');

            try {
                const res = await fetch(`/api/search?q=${encodeURIComponent(q)}&limit=4`);
                const data = await res.json();
                if (!data.results || !data.results.length) {
                    searchResults.innerHTML = `<div class="small text-muted py-2">No direct match found. <a href="/ask?q=${encodeURIComponent(q)}">Ask askKBT AI →</a></div>`;
                    return;
                }
                const html = data.results.map((r) => `
                    <div class="border-top pt-2 mt-2">
                        <div class="d-flex justify-content-between align-items-start gap-2">
                            <div class="fw-semibold small text-dark">${escapeHtml(r.title)}</div>
                            <span class="badge badge-soft-blue text-capitalize">${escapeHtml(r.category)}</span>
                        </div>
                        <div class="text-muted" style="font-size:0.78rem;">${escapeHtml(r.snippet)}</div>
                        ${r.source_url ? `<a href="${escapeAttr(r.source_url)}" target="_blank" rel="noopener" class="small text-decoration-none">Official Source <i class="fas fa-external-link-alt ms-1" style="font-size:0.65rem;"></i></a>` : ''}
                    </div>
                `).join('');
                searchResults.innerHTML = html + `<div class="border-top pt-2 mt-2 text-end"><a href="/ask?q=${encodeURIComponent(q)}" class="btn btn-sm btn-navy">Ask askKBT about this <i class="fas fa-arrow-right ms-1"></i></a></div>`;
            } catch (err) {
                searchResults.innerHTML = '<div class="small text-danger py-2">Search unavailable right now.</div>';
            }
        });
    }

    function escapeHtml(str) {
        return String(str || '').replace(/[&<>"']/g, (c) => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
        }[c]));
    }

    function escapeAttr(str) {
        const s = String(str || '');
        if (/^https?:\/\//i.test(s) || s.startsWith('/')) {
            return escapeHtml(s);
        }
        return '#';
    }
})();
