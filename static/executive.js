// Executive Dashboard JavaScript

// State management
let allClientsData = [];
let allProjectsData = [];
let allTeamsData = [];

window.loadExecutiveOverview = async function() {
    try {
        const response = await fetch('/api/executive/overview');
        const data = await response.json();
        if (data.status === 'success') {
            const badge = document.getElementById('dataModeBadge');
            if (badge && data.meta && data.meta.data_mode) {
                badge.style.display = 'inline-flex';
                badge.textContent = data.meta.data_mode.label || data.meta.data_mode.kind || 'Data Mode';
                if (data.meta.data_mode.details) {
                    badge.title = data.meta.data_mode.details;
                }
            }

            if (typeof renderAlerts === 'function') {
                renderAlerts(data.alerts || [], 'execAlerts', '🚨 Executive Alerts', '✅ No executive alerts');
            }

            const showEcon = !!window.showDemoEconomics;
            document.getElementById('execRevenue').textContent = showEcon ? `$${Math.round(data.financial_health.total_revenue).toLocaleString()}` : 'Hidden';
            document.getElementById('execMargin').textContent = showEcon ? `Margin: ${data.financial_health.margin_percent}% ($${Math.round(data.financial_health.margin).toLocaleString()})` : '';
            document.getElementById('execUtilization').textContent = `${data.financial_health.utilization_rate}%`;
            document.getElementById('execDeepWork').textContent = `${data.team_health.deep_work_ratio}%`;
            document.getElementById('execRisk').textContent = data.delivery_health.projects_at_risk;
            document.getElementById('execRiskDetail').textContent = `of ${data.delivery_health.total_projects} projects`;
            document.getElementById('execBillable').textContent = `${data.portfolio_mix.billable_ratio}%`;
            document.getElementById('execInternal').textContent = `${data.portfolio_mix.internal_investment}%`;
            document.getElementById('execRework').textContent = `${data.portfolio_mix.rework_waste}%`;
            document.getElementById('execTopClient').textContent = data.portfolio_mix.top_client.name;
            document.getElementById('execTopClientPercent').textContent = showEcon ? `${data.portfolio_mix.top_client.revenue_percent}% of revenue` : '';

            // Capacity & Workforce Health metrics
            const totalHours = data.team_health.total_hours || 0;
            const peopleCount = data.team_health.people_count || 1;
            const avgHours = (totalHours / peopleCount).toFixed(1);
            document.getElementById('execTotalHours').textContent = `${totalHours.toFixed(0)}h`;
            document.getElementById('execAvgHours').textContent = `${avgHours}h`;
            document.getElementById('execHighFrag').textContent = data.team_health.high_fragmentation_count || 0;
            document.getElementById('execMeetingOverload').textContent = data.team_health.meeting_overload_count || 0;

            // Avg confidence
            const avgConf = data.team_health.avg_confidence || 0;
            document.getElementById('execAvgConfidence').textContent = `${(avgConf * 100).toFixed(0)}%`;

            // Trend indicators (calculated from API)
            if (data.trends) {
                const utilTrend = data.trends.utilization_trend || 0;
                const deepTrend = data.trends.deep_work_trend || 0;
                const reworkTrend = data.trends.rework_trend || 0;
                
                const formatTrend = (val) => val >= 0 ? `+${val}%` : `${val}%`;
                const trendColor = (val, inverse = false) => {
                    if (inverse) return val <= 0 ? '#10b981' : '#ef4444';
                    return val >= 0 ? '#10b981' : '#ef4444';
                };
                
                document.getElementById('execUtilTrend').textContent = formatTrend(utilTrend);
                document.getElementById('execUtilTrend').style.color = trendColor(utilTrend);
                document.getElementById('execDeepTrend').textContent = formatTrend(deepTrend);
                document.getElementById('execDeepTrend').style.color = trendColor(deepTrend);
                document.getElementById('execReworkTrend').textContent = formatTrend(reworkTrend);
                document.getElementById('execReworkTrend').style.color = trendColor(reworkTrend, true); // inverse: negative is good
            }

            if (typeof propagateStatTooltips === 'function') {
                propagateStatTooltips(document.getElementById('executiveView') || document);
            }
        }
        if (typeof refreshIcons === 'function') refreshIcons();
    } catch (error) {
        console.error('Error:', error);
    }
};
window.loadExecutiveClients = async function() {
    try {
        const response = await fetch('/api/executive/clients');
        const data = await response.json();
        if (data.status === 'success') {
            allClientsData = data.clients;
            const showEcon = !!window.showDemoEconomics;
            const html = data.clients.map(c => `<div class="stat-card" style="padding:1.5rem;cursor:pointer"><h4>${c.name}</h4>${showEcon ? `<p>Revenue: $${Math.round(c.financials.revenue).toLocaleString()}</p><p>Margin: ${c.financials.margin_percent}%</p>` : ''}<p>Projects: ${c.delivery.active_projects}</p></div>`).join('');
            document.getElementById('clientCards').innerHTML = '<div class="cards-grid">' + html + '</div>';
        }
        if (typeof refreshIcons === 'function') refreshIcons();
    } catch (error) {
        console.error('Error:', error);
    }
};
window.loadExecutiveProjects = async function() {
    try {
        const response = await fetch('/api/executive/projects');
        const data = await response.json();
        if (data.status === 'success') {
            allProjectsData = data.projects;
            const html = data.projects.map(p => `<div class="stat-card" style="padding:1.5rem"><h4>${p.name}</h4><p>Client: ${p.client_name}</p><p>Status: ${p.status}</p><p>Budget: ${p.budget_tracking.burn_rate}%</p></div>`).join('');
            document.getElementById('projectCards').innerHTML = '<div class="cards-grid">' + html + '</div>';
        }
        if (typeof refreshIcons === 'function') refreshIcons();
    } catch (error) {
        console.error('Error:', error);
    }
};
window.loadExecutiveTeams = async function() {
    try {
        const response = await fetch('/api/executive/teams');
        const data = await response.json();
        if (data.status === 'success') {
            allTeamsData = data.teams;
            const showEcon = !!window.showDemoEconomics;
            const html = data.teams.map(t => `<div class="stat-card" style="padding:1.5rem"><h4>${t.team_name}</h4><p>Members: ${t.headcount}</p>${showEcon ? `<p>Revenue: $${Math.round(t.financials.revenue).toLocaleString()}</p>` : ''}<p>Utilization: ${t.capacity_planning.current_utilization}%</p></div>`).join('');
            document.getElementById('teamCards').innerHTML = '<div class="cards-grid">' + html + '</div>';
        }
        if (typeof refreshIcons === 'function') refreshIcons();
    } catch (error) {
        console.error('Error:', error);
    }
};

// Navigation handler
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.exec-nav-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const level = btn.dataset.level;
            document.querySelectorAll('.exec-nav-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            document.querySelectorAll('.exec-level').forEach(l => l.style.display = 'none');
            const levelMap = {'overview': 'execOverview', 'clients': 'execClients', 'projects': 'execProjects', 'teams': 'execTeams'};
            document.getElementById(levelMap[level]).style.display = 'block';
            if (level === 'overview') window.loadExecutiveOverview();
            else if (level === 'clients') window.loadExecutiveClients();
            else if (level === 'projects') window.loadExecutiveProjects();
            else if (level === 'teams') window.loadExecutiveTeams();
        });
    });
});
