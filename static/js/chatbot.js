(function () {
    function escapeHtml(str) {
        return String(str || '').replace(/[&<>"']/g, (c) => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
        }[c]));
    }

    function safeUrl(url) {
        const s = String(url || '').trim();
        return (/^https?:\/\//i.test(s) || s.startsWith('/')) ? s : '';
    }

    function renderMarkdownLite(text) {
        let html = escapeHtml(text);
        html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
        html = html.replace(/\*([^*\n]+?)\*/g, '<em>$1</em>');
        html = html.replace(/(https?:\/\/[^\s<)]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
        html = html.replace(/\n/g, '<br>');
        return html;
    }

    function speakText(text, lang) {
        if (!('speechSynthesis' in window)) {
            alert('Text-to-speech is not supported in this browser.');
            return;
        }
        window.speechSynthesis.cancel();
        const plain = text.replace(/\*\*/g, '').replace(/[*_#]/g, '').replace(/https?:\/\/\S+/g, '');
        const utter = new SpeechSynthesisUtterance(plain);
        utter.lang = lang === 'mr' ? 'mr-IN' : (lang === 'hi' ? 'hi-IN' : 'en-IN');
        utter.rate = 0.98;
        window.speechSynthesis.speak(utter);
    }

    function setupVoiceInput(micBtn, targetInput, getLang) {
        if (!micBtn || !targetInput) return;
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRec) {
            micBtn.title = 'Voice input requires Chrome/Edge';
            micBtn.addEventListener('click', () => alert('Voice input is not supported in this browser. Try Chrome or Edge.'));
            return;
        }
        const recognition = new SpeechRec();
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;
        let listening = false;

        recognition.onstart = () => {
            listening = true;
            micBtn.classList.add('recording');
        };
        recognition.onend = () => {
            listening = false;
            micBtn.classList.remove('recording');
        };
        recognition.onerror = () => {
            listening = false;
            micBtn.classList.remove('recording');
        };
        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            targetInput.value = transcript;
            targetInput.focus();
        };

        micBtn.addEventListener('click', () => {
            if (listening) {
                recognition.stop();
            } else {
                const lang = getLang();
                recognition.lang = lang === 'mr' ? 'mr-IN' : (lang === 'hi' ? 'hi-IN' : 'en-IN');
                recognition.start();
            }
        });
    }

    function createChatController(opts) {
        const {
            messagesEl, formEl, inputEl, micBtn, langSelect,
            suggestionsEl, getMode, onMetaUpdate,
        } = opts;
        if (!messagesEl || !formEl || !inputEl) return null;

        const history = [];

        function appendBubble(role, text, meta) {
            const wrap = document.createElement('div');
            wrap.className = `msg-bubble ${role}`;

            const body = document.createElement('div');
            body.innerHTML = role === 'bot' ? renderMarkdownLite(text) : escapeHtml(text);
            wrap.appendChild(body);

            if (role === 'bot' && meta) {
                if (Array.isArray(meta.sources) && meta.sources.length) {
                    const srcDiv = document.createElement('div');
                    srcDiv.className = 'd-flex flex-wrap gap-1 mt-2';
                    meta.sources.forEach((s) => {
                        const url = safeUrl(s.source_url);
                        if (url) {
                            const a = document.createElement('a');
                            a.href = url;
                            a.target = '_blank';
                            a.rel = 'noopener';
                            a.className = 'source-chip';
                            a.innerHTML = `<i class="fas fa-link"></i> ${escapeHtml(s.title)}`;
                            srcDiv.appendChild(a);
                        } else {
                            const span = document.createElement('span');
                            span.className = 'source-chip';
                            span.innerHTML = `<i class="fas fa-file-pdf"></i> ${escapeHtml(s.title)}`;
                            srcDiv.appendChild(span);
                        }
                    });
                    wrap.appendChild(srcDiv);
                }

                const footer = document.createElement('div');
                footer.className = 'msg-meta';
                const langTag = meta.language ? meta.language.toUpperCase() : 'EN';
                const timeTag = meta.response_time_ms != null ? `${meta.response_time_ms} ms` : '';
                const modeTag = meta.llm_mode || '';
                footer.innerHTML = `<span>${escapeHtml(modeTag)}</span><span>&middot;</span><span>${escapeHtml(langTag)}</span>${timeTag ? `<span>&middot;</span><span>${escapeHtml(timeTag)}</span>` : ''}`;

                const tts = document.createElement('button');
                tts.type = 'button';
                tts.className = 'tts-btn ms-auto';
                tts.title = 'Read aloud';
                tts.innerHTML = '<i class="fas fa-volume-up"></i>';
                tts.addEventListener('click', () => speakText(text, meta.language || 'en'));
                footer.appendChild(tts);
                wrap.appendChild(footer);
            }

            messagesEl.appendChild(wrap);
            messagesEl.scrollTop = messagesEl.scrollHeight;
            return wrap;
        }

        function renderSuggestions(list) {
            if (!suggestionsEl || !Array.isArray(list)) return;
            suggestionsEl.innerHTML = '';
            list.forEach((q) => {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'suggestion-pill';
                btn.textContent = q;
                btn.addEventListener('click', () => sendMessage(q));
                suggestionsEl.appendChild(btn);
            });
        }

        async function sendMessage(rawText) {
            const text = String(rawText || '').trim();
            if (!text) return;
            inputEl.value = '';
            appendBubble('user', text);
            const typing = appendBubble('bot', 'Thinking...');
            const submitBtn = formEl.querySelector('button[type="submit"]');
            if (submitBtn) submitBtn.disabled = true;

            try {
                const langVal = langSelect ? langSelect.value : 'auto';
                const res = await fetch('/api/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        message: text,
                        history: history.slice(-8),
                        language: langVal,
                        assistant_mode: getMode ? getMode() : 'general',
                    }),
                });
                const data = await res.json();
                typing.remove();
                if (!res.ok) {
                    appendBubble('bot', data.error || 'Could not process your request. Please try again.');
                } else {
                    history.push({ role: 'user', content: text });
                    history.push({ role: 'assistant', content: data.response });
                    appendBubble('bot', data.response, data);
                    if (onMetaUpdate) onMetaUpdate(data);
                }
            } catch (err) {
                typing.remove();
                appendBubble('bot', 'Network error: unable to reach the askKBT server.');
            } finally {
                if (submitBtn) submitBtn.disabled = false;
                inputEl.focus();
            }
        }

        formEl.addEventListener('submit', (e) => {
            e.preventDefault();
            sendMessage(inputEl.value);
        });

        setupVoiceInput(micBtn, inputEl, () => (langSelect ? langSelect.value : 'en'));

        return { sendMessage, appendBubble, renderSuggestions, clearHistory: () => { history.length = 0; } };
    }

    // 1. Floating Widget (present on portal pages)
    const toggleBtn = document.getElementById('chatbot-toggle');
    const closeBtn = document.getElementById('chatbot-close');
    const chatWindow = document.getElementById('chatbot-window');
    if (toggleBtn && chatWindow) {
        const setOpen = (open) => {
            chatWindow.classList.toggle('open', open);
            chatWindow.setAttribute('aria-hidden', String(!open));
            if (open) {
                const inp = document.getElementById('widget-chat-input');
                if (inp) inp.focus();
            }
        };
        toggleBtn.addEventListener('click', () => setOpen(!chatWindow.classList.contains('open')));
        if (closeBtn) closeBtn.addEventListener('click', () => setOpen(false));

        const widgetCtrl = createChatController({
            messagesEl: document.getElementById('widget-chat-messages'),
            formEl: document.getElementById('widget-chat-form'),
            inputEl: document.getElementById('widget-chat-input'),
            micBtn: document.getElementById('widget-mic-btn'),
            langSelect: document.getElementById('widget-lang-select'),
            suggestionsEl: document.getElementById('widget-suggestions'),
            getMode: () => 'general',
        });

        document.querySelectorAll('[data-widget-prompt]').forEach((el) => {
            el.addEventListener('click', () => {
                setOpen(true);
                if (widgetCtrl) widgetCtrl.sendMessage(el.dataset.widgetPrompt);
            });
        });
    }

    // 2. Full-page Ask askKBT Workspace (/ask)
    const askMessages = document.getElementById('ask-messages');
    if (askMessages) {
        let currentMode = askMessages.dataset.initialMode || 'general';
        const modeBadge = document.getElementById('active-mode-badge');
        const modeButtons = document.querySelectorAll('.mode-btn');
        const pdfListEl = document.getElementById('user-pdf-list');
        const pdfUploadForm = document.getElementById('user-pdf-form');
        const pdfFileInput = document.getElementById('user-pdf-input');
        const pdfStatusEl = document.getElementById('user-pdf-status');
        const clearBtn = document.getElementById('clear-chat-btn');
        const smartSearchInput = document.getElementById('workspace-search-input');
        const smartSearchBtn = document.getElementById('workspace-search-btn');
        const smartSearchOut = document.getElementById('workspace-search-results');

        const ctrl = createChatController({
            messagesEl: askMessages,
            formEl: document.getElementById('ask-form'),
            inputEl: document.getElementById('ask-input'),
            micBtn: document.getElementById('ask-mic-btn'),
            langSelect: document.getElementById('ask-lang-select'),
            suggestionsEl: document.getElementById('ask-suggestions'),
            getMode: () => currentMode,
        });

        async function switchMode(mode) {
            currentMode = mode;
            modeButtons.forEach((b) => b.classList.toggle('active', b.dataset.mode === mode));
            if (modeBadge) {
                const labels = {
                    general: 'General Assistant',
                    admission: 'Admission Assistant',
                    department: 'Department Assistant',
                    placement: 'Placement Assistant',
                    pdf: 'PDF Chat Assistant',
                };
                modeBadge.textContent = labels[mode] || 'General Assistant';
            }
            try {
                const res = await fetch(`/api/suggestions?mode=${encodeURIComponent(mode)}`);
                const data = await res.json();
                if (ctrl) ctrl.renderSuggestions(data.suggestions);
            } catch (e) { /* ignore */ }
        }

        modeButtons.forEach((btn) => {
            btn.addEventListener('click', () => switchMode(btn.dataset.mode));
        });

        document.querySelectorAll('#ask-suggestions .suggestion-pill').forEach((btn) => {
            btn.addEventListener('click', () => {
                if (ctrl) ctrl.sendMessage(btn.textContent.trim());
            });
        });

        if (clearBtn && ctrl) {
            clearBtn.addEventListener('click', () => {
                ctrl.clearHistory();
                askMessages.innerHTML = '';
                ctrl.appendBubble('bot', 'Conversation cleared! Ask me anything about KBTCOE, Nashik.');
            });
        }

        // Load user-uploaded PDFs for PDF Chat
        async function loadUserPdfs() {
            if (!pdfListEl) return;
            try {
                const res = await fetch('/api/pdfs');
                const data = await res.json();
                if (!data.pdfs || !data.pdfs.length) {
                    pdfListEl.innerHTML = '<div class="text-white-50 small">No PDFs uploaded yet.</div>';
                    return;
                }
                pdfListEl.innerHTML = '';
                data.pdfs.forEach((p) => {
                    const row = document.createElement('div');
                    row.className = 'd-flex align-items-center justify-content-between gap-2 bg-dark bg-opacity-50 rounded px-2 py-1 small mb-1';
                    row.innerHTML = `<span class="text-truncate" title="${escapeHtml(p.filename)}"><i class="fas fa-file-pdf text-danger me-1"></i>${escapeHtml(p.filename)}</span>`;
                    const del = document.createElement('button');
                    del.type = 'button';
                    del.className = 'btn btn-link btn-sm text-white-50 p-0';
                    del.title = 'Remove PDF';
                    del.innerHTML = '<i class="fas fa-times"></i>';
                    del.addEventListener('click', async () => {
                        await fetch(`/api/pdfs/${p.id}`, { method: 'DELETE' });
                        loadUserPdfs();
                    });
                    row.appendChild(del);
                    pdfListEl.appendChild(row);
                });
            } catch (e) { /* ignore */ }
        }
        loadUserPdfs();

        if (pdfUploadForm && pdfFileInput) {
            pdfUploadForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                const file = pdfFileInput.files[0];
                if (!file) return;
                const fd = new FormData();
                fd.append('file', file);
                if (pdfStatusEl) pdfStatusEl.innerHTML = '<span class="text-info"><i class="fas fa-spinner fa-spin me-1"></i>Indexing PDF...</span>';
                try {
                    const res = await fetch('/api/upload-pdf', { method: 'POST', body: fd });
                    const data = await res.json();
                    if (!res.ok) {
                        if (pdfStatusEl) pdfStatusEl.innerHTML = `<span class="text-warning">${escapeHtml(data.error || 'Upload failed.')}</span>`;
                    } else {
                        if (pdfStatusEl) pdfStatusEl.innerHTML = `<span class="text-success"><i class="fas fa-check-circle me-1"></i>Indexed (${data.pages}p, ${data.chunks_indexed} chunks)</span>`;
                        pdfFileInput.value = '';
                        await loadUserPdfs();
                        switchMode('pdf');
                        if (ctrl) ctrl.appendBubble('bot', data.message);
                    }
                } catch (err) {
                    if (pdfStatusEl) pdfStatusEl.innerHTML = '<span class="text-danger">Upload error.</span>';
                }
            });
        }

        // Smart Semantic Search inside Workspace
        async function runWorkspaceSearch() {
            if (!smartSearchInput || !smartSearchOut) return;
            const q = smartSearchInput.value.trim();
            if (!q) return;
            smartSearchOut.innerHTML = '<div class="small text-white-50">Searching...</div>';
            try {
                const res = await fetch(`/api/search?q=${encodeURIComponent(q)}&limit=4`);
                const data = await res.json();
                if (!data.results || !data.results.length) {
                    smartSearchOut.innerHTML = '<div class="small text-white-50">No matches found.</div>';
                    return;
                }
                smartSearchOut.innerHTML = data.results.map((r) => `
                    <div class="bg-white bg-opacity-10 rounded p-2 mb-2 small">
                        <div class="fw-semibold text-white">${escapeHtml(r.title)}</div>
                        <div class="text-white-50" style="font-size:0.74rem;">${escapeHtml(r.snippet.slice(0, 120))}...</div>
                        ${r.source_url ? `<a href="${safeUrl(r.source_url)}" target="_blank" rel="noopener" class="text-info" style="font-size:0.72rem;">Source ↗</a>` : ''}
                    </div>
                `).join('');
            } catch (err) {
                smartSearchOut.innerHTML = '<div class="small text-warning">Search error.</div>';
            }
        }
        if (smartSearchBtn) smartSearchBtn.addEventListener('click', runWorkspaceSearch);
        if (smartSearchInput) {
            smartSearchInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    runWorkspaceSearch();
                }
            });
        }

        // Auto-send initial query from URL (?q=...)
        const initialQuery = askMessages.dataset.initialQuery;
        if (initialQuery && ctrl) {
            setTimeout(() => ctrl.sendMessage(initialQuery), 150);
        }
    }
})();
