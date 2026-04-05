/**
 * Chart.js helpers for portfolio visualisations.
 */

// Shared defaults
Chart.defaults.color = '#9ca3af';
Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
Chart.defaults.font.family = "'DM Sans', system-ui, sans-serif";

const PALETTE = [
    '#6366f1', '#8b5cf6', '#22d3ee', '#f59e0b', '#10b981',
    '#ec4899', '#3b82f6', '#14b8a6', '#f97316', '#a855f7',
    '#06b6d4', '#84cc16', '#e11d48', '#0ea5e9', '#d946ef',
];

const ACTION_COLORS = {
    'Strong Buy': '#10b981',
    'Buy': '#34d399',
    'Hold': '#f59e0b',
    'Reduce': '#f97316',
    'Sell': '#ef4444',
    'Immediate Sell': '#dc2626',
};

let allocationChart = null;
let actionChart = null;

/**
 * Render the allocation donut chart.
 */
function renderAllocationChart(holdings) {
    const ctx = document.getElementById('allocation-chart');
    if (!ctx) return;

    if (allocationChart) allocationChart.destroy();

    // Take top 10 + "Others"
    const sorted = [...holdings].sort((a, b) => b.current_allocation - a.current_allocation);
    const top = sorted.slice(0, 10);
    const others = sorted.slice(10);
    const othersAlloc = others.reduce((sum, h) => sum + h.current_allocation, 0);

    const labels = top.map(h => h.ticker);
    const data = top.map(h => h.current_allocation);
    const colors = top.map((_, i) => PALETTE[i % PALETTE.length]);

    if (othersAlloc > 0) {
        labels.push('Others');
        data.push(Math.round(othersAlloc * 100) / 100);
        colors.push('#374151');
    }

    allocationChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels,
            datasets: [{
                data,
                backgroundColor: colors,
                borderColor: 'rgba(10, 11, 16, 0.8)',
                borderWidth: 2,
                hoverOffset: 6,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '65%',
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        boxWidth: 12,
                        padding: 12,
                        font: { size: 11 },
                    },
                },
                tooltip: {
                    backgroundColor: 'rgba(18, 19, 28, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    padding: 12,
                    titleFont: { weight: 600 },
                    callbacks: {
                        label: (ctx) => `${ctx.label}: ${ctx.parsed.toFixed(1)}%`,
                    },
                },
            },
        },
    });
}

/**
 * Render the recommendations bar chart.
 */
function renderActionChart(recommendations) {
    const ctx = document.getElementById('action-chart');
    if (!ctx) return;

    if (actionChart) actionChart.destroy();

    // Count actions
    const counts = {};
    recommendations.forEach(r => {
        counts[r.action] = (counts[r.action] || 0) + 1;
    });

    const actions = ['Strong Buy', 'Buy', 'Hold', 'Reduce', 'Sell', 'Immediate Sell'];
    const data = actions.map(a => counts[a] || 0);
    const colors = actions.map(a => ACTION_COLORS[a]);

    actionChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: actions,
            datasets: [{
                data,
                backgroundColor: colors.map(c => c + '33'),
                borderColor: colors,
                borderWidth: 2,
                borderRadius: 6,
                barPercentage: 0.7,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(18, 19, 28, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    padding: 12,
                    callbacks: {
                        label: (ctx) => `${ctx.parsed.y} holding${ctx.parsed.y !== 1 ? 's' : ''}`,
                    },
                },
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { stepSize: 1, font: { size: 11 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                },
                x: {
                    ticks: { font: { size: 10 } },
                    grid: { display: false },
                },
            },
        },
    });
}

window.renderAllocationChart = renderAllocationChart;
window.renderActionChart = renderActionChart;
window.ACTION_COLORS = ACTION_COLORS;
