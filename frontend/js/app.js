/**
 * Main application logic for the Portfolio Analyst dashboard.
 */

(function () {
    'use strict';

    // ─── State ───────────────────────────────────────────
    let currentResult = null;
    let currentFilter = 'all';

    // ─── DOM References ──────────────────────────────────
    const uploadPanel = document.getElementById('upload-panel');
    const uploadZone = document.getElementById('upload-zone');
    const uploadBtn = document.getElementById('upload-btn');
    const fileInput = document.getElementById('file-input');
    const progressPanel = document.getElementById('progress-panel');
    const progressPct = document.getElementById('progress-pct');
    const progressFill = document.getElementById('progress-fill');
    const agentFeed = document.getElementById('agent-feed');
    const dashboard = document.getElementById('dashboard');
    const detailModal = document.getElementById('detail-modal');
    const modalClose = document.getElementById('modal-close');
    const modalContent = document.getElementById('modal-content');

    // ─── Init ────────────────────────────────────────────
    function init() {
        setupUpload();
        setupWebSocket();
        setupFilters();
        setupModal();
    }

    // ─── Upload ──────────────────────────────────────────
    function setupUpload() {
        uploadBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            fileInput.click();
        });

        uploadZone.addEventListener('click', () => fileInput.click());

        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                uploadFile(e.target.files[0]);
            }
        });

        // Drag & drop
        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('dragover');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('dragover');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                uploadFile(e.dataTransfer.files[0]);
            }
        });
    }

    async function uploadFile(file) {
        const ext = file.name.split('.').pop().toLowerCase();
        if (!['xlsx', 'xls', 'csv'].includes(ext)) {
            alert('Please upload an Excel (.xlsx) or CSV file.');
            return;
        }

        // Show progress panel
        uploadPanel.hidden = true;
        progressPanel.hidden = false;
        dashboard.hidden = true;
        agentFeed.innerHTML = '';
        progressFill.style.width = '0%';
        progressPct.textContent = '0%';

        addAgentEvent('Upload', `📄 Uploading ${file.name}...`);

        const formData = new FormData();
        formData.append('file', file);

        try {
            const resp = await fetch('/api/analyse', {
                method: 'POST',
                body: formData,
            });

            if (!resp.ok) {
                const err = await resp.json();
                throw new Error(err.detail || 'Upload failed');
            }

            const data = await resp.json();
            addAgentEvent('Orchestrator', `🚀 Analysis started (${data.task_id})`);
        } catch (err) {
            addAgentEvent('Error', `❌ ${err.message}`);
            setTimeout(() => {
                progressPanel.hidden = true;
                uploadPanel.hidden = false;
            }, 3000);
        }
    }

    // ─── WebSocket Events ────────────────────────────────
    function setupWebSocket() {
        window.wsClient.connect();

        window.wsClient.on('progress', (data) => {
            progressFill.style.width = `${data.pct}%`;
            progressPct.textContent = `${data.pct}%`;
            addAgentEvent(data.stage, data.detail);
        });

        window.wsClient.on('status', (data) => {
            addAgentEvent('Status', data.message);
            if (data.portfolio_summary) {
                const s = data.portfolio_summary;
                addAgentEvent('Portfolio', `💼 ${s.num_holdings} holdings | Value: ${formatCurrency(s.total_value)}`);
            }
        });

        window.wsClient.on('complete', (data) => {
            progressFill.style.width = '100%';
            progressPct.textContent = '100%';
            addAgentEvent('Complete', '🎉 Analysis complete!');

            currentResult = data.result;

            setTimeout(() => {
                progressPanel.hidden = true;
                dashboard.hidden = false;
                renderDashboard(currentResult);
            }, 1000);
        });

        window.wsClient.on('error', (data) => {
            addAgentEvent('Error', `❌ ${data.error}`);
        });
    }

    function addAgentEvent(stage, detail) {
        const el = document.createElement('div');
        el.className = 'agent-event';
        el.innerHTML = `
            <span class="agent-event__stage">${stage}</span>
            <span class="agent-event__detail">${detail}</span>
        `;
        agentFeed.appendChild(el);
        agentFeed.scrollTop = agentFeed.scrollHeight;
    }

    // ─── Dashboard Rendering ─────────────────────────────
    function renderDashboard(result) {
        if (!result) return;

        renderSummary(result.recommendation);
        renderRisk(result.risk_assessment);
        renderHoldings(result.recommendation?.holdings_analysis || [], result.holdings_analyses || []);
        renderActionPlan(result.recommendation);
        renderMacro(result.macro_analysis);

        // Charts
        if (result.recommendation?.holdings_analysis) {
            window.renderAllocationChart(result.recommendation.holdings_analysis);
            window.renderActionChart(result.recommendation.holdings_analysis);
        }
    }

    function renderSummary(rec) {
        if (!rec) return;

        const healthBadge = document.getElementById('health-badge');
        healthBadge.textContent = rec.portfolio_health;
        healthBadge.className = `badge badge--${rec.portfolio_health.toLowerCase().replace(/ /g, '-')}`;

        document.getElementById('summary-text').textContent = rec.executive_summary;
    }

    function renderRisk(risk) {
        const container = document.getElementById('risk-metrics');
        if (!risk) {
            container.innerHTML = '<p style="color: var(--text-muted);">Risk assessment unavailable</p>';
            return;
        }

        const metrics = [
            { label: 'Beta', value: risk.portfolio_beta?.toFixed(2) || '—', cls: risk.portfolio_beta > 1.2 ? 'negative' : 'neutral' },
            { label: 'Sharpe Ratio', value: risk.sharpe_ratio?.toFixed(2) || '—', cls: risk.sharpe_ratio > 1 ? 'positive' : risk.sharpe_ratio < 0 ? 'negative' : 'neutral' },
            { label: 'Max Drawdown', value: risk.max_drawdown_30d ? `${risk.max_drawdown_30d.toFixed(1)}%` : '—', cls: 'negative' },
            { label: 'Concentration', value: risk.concentration_risk || '—', cls: risk.concentration_risk === 'High' || risk.concentration_risk === 'Extreme' ? 'negative' : 'neutral' },
            { label: 'Diversification', value: risk.diversification_score ? `${risk.diversification_score.toFixed(0)}/100` : '—', cls: risk.diversification_score > 60 ? 'positive' : 'negative' },
            { label: 'VaR 95%', value: risk.var_95 ? `${risk.var_95.toFixed(2)}%` : '—', cls: 'negative' },
        ];

        container.innerHTML = metrics.map(m => `
            <div class="risk-card">
                <div class="risk-card__label">${m.label}</div>
                <div class="risk-card__value risk-card__value--${m.cls}">${m.value}</div>
            </div>
        `).join('');
    }

    function renderHoldings(recommendations, analyses) {
        const tbody = document.getElementById('holdings-tbody');
        if (!recommendations.length) {
            tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:var(--text-muted)">No holdings data</td></tr>';
            return;
        }

        // Merge recommendations with analyses
        const rows = recommendations.map(rec => {
            const analysis = analyses.find(a => a.ticker === rec.ticker) || {};
            return { ...rec, analysis };
        });

        tbody.innerHTML = rows.map(row => {
            const holdingType = row.analysis?.holding_type || row.analysis?.analysis?.holding_type || '—';
            const currentValue = row.analysis?.current_value ?? row.analysis?.analysis?.current_value;
            const allocationPct = row.current_allocation ?? row.analysis?.allocation_pct ?? row.analysis?.analysis?.allocation_pct;
            const profitLossPct = row.analysis?.profit_loss_pct ?? row.analysis?.analysis?.profit_loss_pct;
            const pnlClass = (profitLossPct || 0) >= 0 ? 'positive' : 'negative';
            const actionColor = window.ACTION_COLORS[row.action] || '#6b7280';
            const show = currentFilter === 'all' || row.action === currentFilter;

            return `
                <tr data-ticker="${row.ticker}" data-action="${row.action}" style="display:${show ? '' : 'none'}">
                    <td class="ticker">${row.ticker}</td>
                    <td class="holding-name" title="${escapeHtml(row.name || '—')}">${row.name || '—'}</td>
                    <td>${holdingType}</td>
                    <td>${typeof currentValue === 'number' ? formatCurrency(currentValue) : '—'}</td>
                    <td>${typeof allocationPct === 'number' ? `${allocationPct.toFixed(1)}%` : '—'}</td>
                    <td class="${pnlClass}">${typeof profitLossPct === 'number' ? `${profitLossPct.toFixed(1)}%` : '—'}</td>
                    <td>${row.analysis?.fundamental?.valuation_verdict || '—'}</td>
                    <td>${row.analysis?.technical?.trend || '—'}</td>
                    <td>${row.analysis?.sentiment?.overall_sentiment || '—'}</td>
                    <td><span class="badge" style="background:${actionColor}22;color:${actionColor}">${row.action}</span></td>
                    <td><span class="badge badge--${row.conviction?.toLowerCase() || 'medium'}" style="font-size:0.7rem">${row.conviction || '—'}</span></td>
                </tr>
            `;
        }).join('');

        // Click to expand
        tbody.querySelectorAll('tr').forEach(tr => {
            tr.addEventListener('click', () => showHoldingDetail(tr.dataset.ticker));
        });
    }

    function renderActionPlan(rec) {
        if (!rec) return;

        renderActionList('immediate-actions', rec.immediate_actions);
        renderActionList('short-term-actions', rec.short_term_actions);
        renderActionList('medium-term-actions', rec.medium_term_actions);
    }

    function renderActionList(elementId, items) {
        const el = document.getElementById(elementId);
        if (!items || !items.length) {
            el.innerHTML = '<li style="color:var(--text-muted)">No actions identified</li>';
            return;
        }
        el.innerHTML = items.map(item => `<li>${item}</li>`).join('');
    }

    function renderMacro(macro) {
        const container = document.getElementById('macro-content');
        const badge = document.getElementById('regime-badge');

        if (!macro) {
            container.innerHTML = '<p style="color:var(--text-muted)">Macro analysis unavailable</p>';
            return;
        }

        badge.textContent = macro.market_regime;
        badge.className = `badge badge--${macro.market_regime.toLowerCase().replace(/ /g, '-').replace('_', '-')}`;

        container.innerHTML = `
            <div class="macro-section">
                <h4>Interest Rates</h4>
                <p>${macro.interest_rate_outlook || 'N/A'}</p>
            </div>
            <div class="macro-section">
                <h4>Inflation</h4>
                <p>${macro.inflation_trend || 'N/A'}</p>
            </div>
            <div class="macro-section">
                <h4>Geopolitical Risks</h4>
                <ul>${(macro.key_geopolitical_risks || []).map(r => `<li>${r}</li>`).join('') || '<li>None identified</li>'}</ul>
            </div>
            <div class="macro-section">
                <h4>Sector Outlook</h4>
                <p><strong>Tailwinds:</strong> ${(macro.sector_tailwinds || []).join(', ') || 'None'}</p>
                <p><strong>Headwinds:</strong> ${(macro.sector_headwinds || []).join(', ') || 'None'}</p>
            </div>
            <div class="macro-section">
                <h4>Currency Impact</h4>
                <p>${macro.currency_impact || 'N/A'}</p>
            </div>
            <div class="macro-section">
                <h4>Market Outlook</h4>
                <p>${macro.overall_market_outlook || 'N/A'}</p>
            </div>
        `;
    }

    // ─── Holding Detail Modal ────────────────────────────
    function setupModal() {
        modalClose.addEventListener('click', () => detailModal.hidden = true);
        detailModal.addEventListener('click', (e) => {
            if (e.target === detailModal) detailModal.hidden = true;
        });
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') detailModal.hidden = true;
        });
    }

    function showHoldingDetail(ticker) {
        if (!currentResult) return;

        const analysis = currentResult.holdings_analyses?.find(a => a.ticker === ticker);
        const rec = currentResult.recommendation?.holdings_analysis?.find(r => r.ticker === ticker);

        if (!analysis && !rec) return;

        let html = `<h2>${ticker} — ${analysis?.name || rec?.name || ''}</h2>`;

        // Recommendation
        if (rec) {
            const color = window.ACTION_COLORS[rec.action] || '#6b7280';
            html += `
                <div style="display:flex;gap:12px;align-items:center;margin-bottom:16px;">
                    <span class="badge" style="background:${color}22;color:${color};font-size:1rem;padding:6px 16px;">${rec.action}</span>
                    <span style="color:var(--text-secondary)">${rec.conviction} Conviction</span>
                </div>
                <p style="color:var(--text-secondary);margin-bottom:16px;">${rec.rationale || ''}</p>
            `;
        }

        // Fundamental
        if (analysis?.fundamental) {
            const f = analysis.fundamental;
            html += `
                <h3>🔬 Fundamental Analysis</h3>
                <div class="detail-row">
                    <div class="detail-item"><span class="detail-item__label">Valuation</span><span class="detail-item__value">${f.valuation_verdict}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Financial Health</span><span class="detail-item__value">${f.financial_health}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Growth</span><span class="detail-item__value">${f.growth_outlook}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Confidence</span><span class="detail-item__value">${(f.confidence * 100).toFixed(0)}%</span></div>
                </div>
                ${f.bull_case ? `<p style="color:var(--color-positive);font-size:0.88rem;">🐂 ${f.bull_case}</p>` : ''}
                ${f.bear_case ? `<p style="color:var(--color-negative);font-size:0.88rem;">🐻 ${f.bear_case}</p>` : ''}
            `;
        }

        // Technical
        if (analysis?.technical) {
            const t = analysis.technical;
            html += `
                <h3>📈 Technical Analysis</h3>
                <div class="detail-row">
                    <div class="detail-item"><span class="detail-item__label">Trend</span><span class="detail-item__value">${t.trend}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Momentum</span><span class="detail-item__value">${t.momentum}</span></div>
                    <div class="detail-item"><span class="detail-item__label">RSI (14)</span><span class="detail-item__value">${t.rsi_14?.toFixed(1)}</span></div>
                    <div class="detail-item"><span class="detail-item__label">MACD Signal</span><span class="detail-item__value">${t.macd_signal}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Support</span><span class="detail-item__value">${t.support_level}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Resistance</span><span class="detail-item__value">${t.resistance_level}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Verdict</span><span class="detail-item__value">${t.technical_verdict}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Confidence</span><span class="detail-item__value">${(t.confidence * 100).toFixed(0)}%</span></div>
                </div>
            `;
        }

        // Sentiment
        if (analysis?.sentiment) {
            const s = analysis.sentiment;
            html += `
                <h3>📰 News & Sentiment</h3>
                <div class="detail-row">
                    <div class="detail-item"><span class="detail-item__label">Sentiment</span><span class="detail-item__value">${s.overall_sentiment}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Score</span><span class="detail-item__value">${s.sentiment_score?.toFixed(2)}</span></div>
                </div>
                ${s.narrative_summary ? `<p style="color:var(--text-secondary);font-size:0.88rem;margin-bottom:12px;">${s.narrative_summary}</p>` : ''}
                ${s.key_headlines?.length ? `<div style="margin-bottom:12px;">${s.key_headlines.map(h => `<p style="font-size:0.82rem;color:var(--text-muted);padding:4px 0;">• ${h}</p>`).join('')}</div>` : ''}
            `;
        }

        // ETF
        if (analysis?.etf) {
            const e = analysis.etf;
            html += `
                <h3>📊 ETF Analysis</h3>
                <div class="detail-row">
                    <div class="detail-item"><span class="detail-item__label">Category</span><span class="detail-item__value">${e.category}</span></div>
                    <div class="detail-item"><span class="detail-item__label">Expense Ratio</span><span class="detail-item__value">${(e.expense_ratio * 100).toFixed(2)}%</span></div>
                </div>
                ${e.portfolio_overlap?.length ? `<p style="color:var(--color-hold);font-size:0.88rem;">⚠️ Overlap with: ${e.portfolio_overlap.join(', ')}</p>` : ''}
                ${e.recommendation ? `<p style="color:var(--text-secondary);font-size:0.88rem;">${e.recommendation}</p>` : ''}
            `;
        }

        modalContent.innerHTML = html;
        detailModal.hidden = false;
    }

    // ─── Filters ─────────────────────────────────────────
    function setupFilters() {
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                currentFilter = btn.dataset.filter;
                applyFilter();
            });
        });
    }

    function applyFilter() {
        const rows = document.querySelectorAll('#holdings-tbody tr');
        rows.forEach(row => {
            if (currentFilter === 'all' || row.dataset.action === currentFilter) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    }

    // ─── Utilities ───────────────────────────────────────
    function formatCurrency(value) {
        if (typeof value !== 'number') return '—';
        return new Intl.NumberFormat('en-GB', {
            style: 'currency',
            currency: 'GBP',
            minimumFractionDigits: 0,
            maximumFractionDigits: 0,
        }).format(value);
    }

    function truncate(str, len) {
        if (!str) return '—';
        return str.length > len ? str.substring(0, len) + '…' : str;
    }

    function escapeHtml(value) {
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    // ─── Boot ────────────────────────────────────────────
    document.addEventListener('DOMContentLoaded', init);

})();
