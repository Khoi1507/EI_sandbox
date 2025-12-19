// Additional helper functions for EI Web Demo

function generatePersonaRecommendations(analysis, personName) {
    const recs = [];
    const totalMinutes = analysis.total_work_minutes || 0;
    const deepBlocks = analysis.deep_work_blocks || 0;
    const fragBlocks = analysis.fragmented_blocks || 0;
    const totalBlocks = analysis.total_blocks || 1;
    const meetingLoad = analysis.meeting_load || {};
    const billableMinutes = analysis.billable_minutes || 0;
    const billablePercent = totalMinutes > 0 ? (billableMinutes / totalMinutes) * 100 : 0;
    const deepPercent = (deepBlocks / totalBlocks) * 100;
    const fragPercent = (fragBlocks / totalBlocks) * 100;

    if (fragPercent > 50) {
        recs.push({
            icon: 'zap-off',
            text: `<strong>Reduce fragmentation:</strong> ${fragBlocks} of ${totalBlocks} blocks show high context switching. Consider blocking 2-hour focus windows in the morning.`,
            priority: 'high'
        });
    }
    if (deepPercent < 20 && totalBlocks > 3) {
        recs.push({
            icon: 'flame',
            text: `<strong>Increase deep work:</strong> Only ${deepPercent.toFixed(0)}% of work blocks are deep work. Try "no-meeting" mornings or use focus mode tools.`,
            priority: 'high'
        });
    }
    if (meetingLoad.status === 'OVERLOADED') {
        recs.push({
            icon: 'calendar-x',
            text: `<strong>Meeting overload:</strong> ${meetingLoad.meeting_percentage || 0}% of time in meetings. Audit recurring meetings and delegate where possible.`,
            priority: 'critical'
        });
    } else if (meetingLoad.meeting_percentage > 30) {
        recs.push({
            icon: 'calendar-clock',
            text: `<strong>High meeting load:</strong> ${meetingLoad.meeting_percentage}% of time in meetings. Consider async updates for status syncs.`,
            priority: 'medium'
        });
    }
    if (billablePercent < 50 && totalMinutes > 120) {
        recs.push({
            icon: 'dollar-sign',
            text: `<strong>Low billability:</strong> Only ${billablePercent.toFixed(0)}% of observed time is billable. Review project allocation and reduce internal overhead.`,
            priority: 'high'
        });
    }
    if (analysis.context_switches > 20) {
        recs.push({
            icon: 'shuffle',
            text: `<strong>High context switching:</strong> ${analysis.context_switches} switches detected. Batch similar tasks and minimize tool-hopping.`,
            priority: 'medium'
        });
    }
    if (deepPercent > 40) {
        recs.push({
            icon: 'check-circle',
            text: `<strong>Strong focus:</strong> ${deepPercent.toFixed(0)}% deep work ratio is excellent. Maintain current work patterns.`,
            priority: 'positive'
        });
    }
    if (recs.length === 0) {
        recs.push({
            icon: 'thumbs-up',
            text: `<strong>On track:</strong> No critical productivity issues detected. Keep up the good work!`,
            priority: 'positive'
        });
    }
    return recs;
}

function renderRecommendations(recommendations, analysis, personName) {
    const container = document.getElementById('recommendations');
    
    let recs = recommendations;
    if ((!recs || recs.length === 0) && analysis) {
        recs = generatePersonaRecommendations(analysis, personName);
    }
    if (!recs || recs.length === 0) {
        container.style.display = 'none';
        return;
    }
    
    container.style.display = 'block';
    
    let html = '<h4><i data-lucide="target" style="width:20px;height:20px;"></i> Actionable Recommendations</h4>';
    
    recs.forEach(rec => {
        const priorityColor = rec.priority === 'critical' ? '#ef4444' : rec.priority === 'high' ? '#f59e0b' : rec.priority === 'positive' ? '#10b981' : '#6366f1';
        html += `
            <div class="recommendation-item" style="display: flex; align-items: flex-start; gap: 0.75rem; border-left: 3px solid ${priorityColor}; padding-left: 1rem; margin-bottom: 0.75rem;">
                <div class="recommendation-icon" style="flex-shrink: 0;"><i data-lucide="${rec.icon}" style="width:18px;height:18px;color:${priorityColor};"></i></div>
                <div class="recommendation-text" style="flex: 1;">${rec.text}</div>
            </div>
        `;
    });
    
    container.innerHTML = html;
    
    // Initialize Lucide icons after rendering
    refreshIcons();
}

async function loadReviewQueue() {
    const container = document.getElementById('reviewQueue');
    if (!container) return;

    try {
        const response = await fetch('/api/review-queue');
        const data = await response.json();
        if (data.status !== 'success') {
            container.innerHTML = '';
            return;
        }

        if (!data.items || data.items.length === 0) {
            container.innerHTML = '<div class="alert-item"><div class="alert-content"><div class="alert-message"><i data-lucide="check-circle" style="width:16px;height:16px;color:#10b981;"></i> No items requiring human review</div></div></div>';
            refreshIcons();
            return;
        }

        renderReviewQueue(data.items, container);
    } catch (e) {
        container.innerHTML = '<div class="alert-item"><div class="alert-content"><div class="alert-message">Error loading review queue</div></div></div>';
    }
}

function renderReviewQueue(items, container) {
    const containerId = 'reviewQueue';

    const byPerson = {};
    const byProject = {};
    items.forEach(item => {
        const pKey = item.person_name || 'Unknown';
        const projKey = item.project_id || 'unknown';
        if (!byPerson[pKey]) byPerson[pKey] = [];
        byPerson[pKey].push(item);
        if (!byProject[projKey]) byProject[projKey] = [];
        byProject[projKey].push(item);
    });

    if (!window.reviewQueueGroupMode) window.reviewQueueGroupMode = 'all';
    const mode = window.reviewQueueGroupMode;

    function renderSingleItem(item) {
        const conf = typeof item.confidence === 'number' ? Math.round(item.confidence * 100) : 0;
        const when = item.date ? item.date : '';
        const time = item.start ? `${item.start}–${item.end}` : '';
        return `
            <div class="alert-item warning" style="margin-bottom: 0.5rem; padding: 0.75rem; background: var(--card-bg); border-radius: 8px; border-left: 4px solid #f59e0b;">
                <div style="display:flex; justify-content: space-between; gap: 0.75rem; align-items: center;">
                    <div style="flex:1;">
                        <div style="font-weight:500; font-size: 0.875rem; margin-bottom: 0.25rem;"><i data-lucide="alert-circle" style="width:14px;height:14px;color:#f59e0b;"></i> ${item.person_name} • ${when} ${time}</div>
                        <div style="color: var(--text-secondary); font-size: 0.8125rem;">Project: ${item.project_id || 'unknown'} • Confidence: ${conf}%</div>
                    </div>
                    <button onclick="window.openEvidence && window.openEvidence('${item.person_id}', '${item.block_id}', '${item.date}')" style="padding: 0.25rem 0.5rem; border: 1px solid var(--card-border); border-radius: 4px; background: var(--card-bg); cursor: pointer; font-size: 0.75rem;">
                        <i data-lucide="search" style="width:12px;height:12px;"></i> View
                    </button>
                </div>
            </div>
        `;
    }

    function renderGroup(groupName, groupItems, groupIcon) {
        const groupId = `reviewGroup_${groupName.replace(/\s+/g, '_')}`;
        return `
            <div style="margin-bottom: 0.75rem; border: 1px solid var(--card-border); border-radius: 8px; overflow: hidden;">
                <div onclick="window.toggleReviewGroup('${groupId}')" style="display: flex; justify-content: space-between; align-items: center; padding: 0.625rem 0.875rem; background: var(--lighter-gray); cursor: pointer;">
                    <span style="font-weight: 600; font-size: 0.875rem;"><i data-lucide="${groupIcon}" style="width:14px;height:14px;"></i> ${groupName} (${groupItems.length})</span>
                    <i data-lucide="chevron-down" id="${groupId}_icon" style="width:14px;height:14px; transition: transform 0.2s;"></i>
                </div>
                <div id="${groupId}" style="max-height: 0; overflow: hidden; transition: max-height 0.3s ease;">
                    <div style="padding: 0.5rem; max-height: 200px; overflow-y: auto;">
                        ${groupItems.map(item => renderSingleItem(item)).join('')}
                    </div>
                </div>
            </div>
        `;
    }

    let html = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; flex-wrap: wrap; gap: 0.5rem;">
            <span style="font-weight: 500; font-size: 0.875rem;"><i data-lucide="clipboard-list" style="width:16px;height:16px;"></i> ${items.length} item(s) need review</span>
            <div style="display: flex; gap: 0.5rem;">
                <select onchange="window.setReviewQueueGroupMode(this.value)" style="padding: 0.25rem 0.5rem; border: 1px solid var(--card-border); border-radius: 4px; background: var(--card-bg); font-size: 0.75rem;">
                    <option value="all" ${mode === 'all' ? 'selected' : ''}>All</option>
                    <option value="person" ${mode === 'person' ? 'selected' : ''}>By Person (${Object.keys(byPerson).length})</option>
                    <option value="project" ${mode === 'project' ? 'selected' : ''}>By Project (${Object.keys(byProject).length})</option>
                </select>
                <button onclick="window.toggleReviewQueueList()" style="padding: 0.25rem 0.5rem; border: 1px solid var(--card-border); border-radius: 4px; background: var(--card-bg); cursor: pointer; font-size: 0.75rem;">
                    <span id="reviewQueueToggleText">Expand</span>
                    <i data-lucide="chevron-down" id="reviewQueueToggleIcon" style="width:12px;height:12px; transition: transform 0.2s;"></i>
                </button>
            </div>
        </div>
        <div id="reviewQueueList" style="max-height: 200px; overflow-y: auto; transition: max-height 0.3s ease;">
    `;

    if (mode === 'all') {
        items.forEach(item => { html += renderSingleItem(item); });
    } else if (mode === 'person') {
        Object.keys(byPerson).sort().forEach(name => {
            html += renderGroup(name, byPerson[name], 'user');
        });
    } else if (mode === 'project') {
        Object.keys(byProject).sort().forEach(name => {
            html += renderGroup(name === 'unknown' ? 'Unknown Project' : name.replace(/_/g, ' '), byProject[name], 'folder');
        });
    }

    html += '</div>';
    container.innerHTML = html;
    window.lastReviewQueueItems = items;
    refreshIcons();
}

window.setReviewQueueGroupMode = function(mode) {
    window.reviewQueueGroupMode = mode;
    const container = document.getElementById('reviewQueue');
    if (container && window.lastReviewQueueItems) {
        renderReviewQueue(window.lastReviewQueueItems, container);
    }
};

window.toggleReviewGroup = function(groupId) {
    const el = document.getElementById(groupId);
    const icon = document.getElementById(groupId + '_icon');
    if (!el) return;
    if (el.style.maxHeight === '0px' || el.style.maxHeight === '') {
        el.style.maxHeight = '1500px';
        if (icon) icon.style.transform = 'rotate(180deg)';
    } else {
        el.style.maxHeight = '0px';
        if (icon) icon.style.transform = 'rotate(0deg)';
    }
};

window.toggleReviewQueueList = function() {
    const list = document.getElementById('reviewQueueList');
    const icon = document.getElementById('reviewQueueToggleIcon');
    const text = document.getElementById('reviewQueueToggleText');
    if (!list) return;
    if (!window.reviewQueueExpanded) window.reviewQueueExpanded = false;
    window.reviewQueueExpanded = !window.reviewQueueExpanded;
    if (window.reviewQueueExpanded) {
        list.style.maxHeight = '2000px';
        if (icon) icon.style.transform = 'rotate(180deg)';
        if (text) text.textContent = 'Collapse';
    } else {
        list.style.maxHeight = '200px';
        if (icon) icon.style.transform = 'rotate(0deg)';
        if (text) text.textContent = 'Expand';
    }
};

window.loadReviewQueue = loadReviewQueue;

function renderCharts(data, billablePercent) {
    // Destroy existing charts
    if (window.billabilityChartInstance) {
        window.billabilityChartInstance.destroy();
    }
    if (window.systemsChartInstance) {
        window.systemsChartInstance.destroy();
    }
    
    // Billability Pie Chart
    const billableCtx = document.getElementById('billabilityChart');
    const billableMinutes = data.timeline.reduce((sum, block) => sum + block.billable_minutes, 0);
    const nonBillableMinutes = data.analysis.total_work_minutes - billableMinutes;
    
    window.billabilityChartInstance = new Chart(billableCtx, {
        type: 'doughnut',
        data: {
            labels: ['Billable', 'Non-Billable'],
            datasets: [{
                data: [billableMinutes.toFixed(0), nonBillableMinutes.toFixed(0)],
                backgroundColor: ['#6366f1', '#e2e8f0'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom'
                },
                title: {
                    display: true,
                    text: `Billability: ${billablePercent}%`,
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                }
            }
        }
    });
    
    // Systems Usage Pie Chart
    const systemsCtx = document.getElementById('systemsChart');
    const systemLabels = Object.keys(data.system_usage);
    const systemData = Object.values(data.system_usage);
    
    const colors = [
        '#6366f1', '#8b5cf6', '#ec4899', '#f59e0b', 
        '#10b981', '#3b82f6', '#ef4444', '#14b8a6',
        '#f97316', '#84cc16', '#a855f7'
    ];
    
    window.systemsChartInstance = new Chart(systemsCtx, {
        type: 'doughnut',
        data: {
            labels: systemLabels,
            datasets: [{
                data: systemData,
                backgroundColor: colors.slice(0, systemLabels.length),
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom'
                },
                title: {
                    display: true,
                    text: 'System Usage Distribution',
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                }
            }
        }
    });
}

function toggleBlockDetails(blockElement) {
    blockElement.classList.toggle('expanded');
}

async function loadTeamDashboard() {
    try {
        const response = await fetch('/api/team-dashboard');
        const data = await response.json();
        
        if (data.status === 'success') {
            // Update team metrics
            if (window.showDemoEconomics) {
                document.getElementById('teamRevenue').textContent = `$${Math.round(data.team_metrics.total_revenue).toLocaleString()}`;
                document.getElementById('teamMargin').textContent = `${data.team_metrics.margin_percent}% margin ($${Math.round(data.team_metrics.total_margin).toLocaleString()})`;
            } else {
                document.getElementById('teamRevenue').textContent = 'Hidden';
                document.getElementById('teamMargin').textContent = '';
            }
            document.getElementById('teamBillability').textContent = `${data.team_metrics.avg_billability}%`;
            document.getElementById('teamHours').textContent = `${data.team_metrics.total_billable_hours}h / ${data.team_metrics.total_hours}h`;
            document.getElementById('teamSize').textContent = data.team_metrics.people_count;
            
            const deepWorkPercent = ((data.team_metrics.total_deep_work_blocks / data.team_metrics.total_blocks) * 100).toFixed(0);
            document.getElementById('teamQuality').textContent = `${deepWorkPercent}% deep work`;
            document.getElementById('teamFragmentation').textContent = `${data.team_metrics.total_fragmented_blocks} fragmented blocks`;
            
            // Render alerts
            renderAlerts(data.alerts);
            
            // Render team members
            renderTeamMembers(data.persona_summaries);

            if (typeof propagateStatTooltips === 'function') {
                propagateStatTooltips(document.getElementById('teamView') || document);
            }

            if (typeof loadReviewQueue === 'function') {
                loadReviewQueue();
            }
        }
    } catch (error) {
        console.error('Error loading team dashboard:', error);
    }
}

function renderAlerts(alerts, containerId = 'teamAlerts', heading = '🚨 Alerts & Action Items', emptyMessage = '✅ No critical alerts') {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    if (!alerts || alerts.length === 0) {
        container.innerHTML = `<div class="alert-item"><div class="alert-content"><div class="alert-message">${emptyMessage}</div></div></div>`;
        return;
    }

    const byPerson = {};
    const byProject = {};
    const byClient = {};
    alerts.forEach(a => {
        const pKey = a.person || 'Unknown';
        const projKey = a.project_id || 'unknown';
        const cKey = a.client_id || 'unknown';
        if (!byPerson[pKey]) byPerson[pKey] = [];
        byPerson[pKey].push(a);
        if (!byProject[projKey]) byProject[projKey] = [];
        byProject[projKey].push(a);
        if (!byClient[cKey]) byClient[cKey] = [];
        byClient[cKey].push(a);
    });

    if (!window.alertGroupMode) window.alertGroupMode = {};
    if (!window.alertGroupMode[containerId]) window.alertGroupMode[containerId] = 'all';
    const mode = window.alertGroupMode[containerId];
    
    const listId = `alertsList_${containerId}`;
    const toggleTextId = `alertsToggleText_${containerId}`;
    const toggleIconId = `alertsToggleIcon_${containerId}`;

    let html = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; flex-wrap: wrap; gap: 0.5rem;">
            <h4>${heading}</h4>
            <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
                <select onchange="window.setAlertGroupMode('${containerId}', this.value)" style="padding: 0.375rem 0.75rem; border: 1px solid var(--card-border); border-radius: 6px; background: var(--card-bg); font-size: 0.8125rem;">
                    <option value="all" ${mode === 'all' ? 'selected' : ''}>All (${alerts.length})</option>
                    <option value="person" ${mode === 'person' ? 'selected' : ''}>By Employee (${Object.keys(byPerson).length})</option>
                    <option value="project" ${mode === 'project' ? 'selected' : ''}>By Project (${Object.keys(byProject).length})</option>
                    <option value="client" ${mode === 'client' ? 'selected' : ''}>By Client (${Object.keys(byClient).length})</option>
                </select>
                <button class="expand-btn" onclick="toggleAlerts('${containerId}')" style="padding: 0.375rem 0.75rem; border: 1px solid var(--card-border); border-radius: 8px; background: var(--card-bg); cursor: pointer; font-size: 0.8125rem;">
                    <span id="${toggleTextId}">Expand</span>
                    <i data-lucide="chevron-down" id="${toggleIconId}" style="width:14px;height:14px;"></i>
                </button>
            </div>
        </div>
        <div id="${listId}" style="max-height: 300px; overflow-y: auto; transition: max-height 0.3s ease;">`;
    
    function renderSingleAlert(alert, index) {
        const iconName = alert.icon || (alert.level === 'critical' ? 'alert-octagon' : 'alert-triangle');
        const iconColor = alert.level === 'critical' ? '#ef4444' : '#f59e0b';
        const personId = alert.person_id || `person_${index}`;
        const canViewEvidence = !!alert.person_id;
        const evidenceBtn = canViewEvidence
            ? `<button onclick="window.openEvidence && window.openEvidence('${alert.person_id}', ${alert.block_id ? `'${String(alert.block_id)}'` : 'null'}, ${alert.date ? `'${String(alert.date)}'` : 'null'})" style="padding: 0.375rem 0.75rem; border: 1px solid var(--card-border); border-radius: 6px; background: var(--card-bg); cursor: pointer; font-size: 0.8125rem; transition: all 0.2s;">
                    <i data-lucide="search" style="width:14px;height:14px;"></i> View Evidence
               </button>`
            : '';
        return `
            <div class="alert-item ${alert.level}" style="margin-bottom: 0.75rem; padding: 0.875rem; background: var(--card-bg); border-radius: 8px; border-left: 4px solid ${alert.level === 'critical' ? '#ef4444' : '#f59e0b'};">
                <div style="display: flex; align-items: start; gap: 0.75rem;">
                    <div class="alert-icon" style="flex-shrink: 0;"><i data-lucide="${iconName}" style="width:20px;height:20px;color:${iconColor};"></i></div>
                    <div class="alert-content" style="flex: 1;">
                        <div class="alert-message" style="font-weight: 500; margin-bottom: 0.375rem; font-size: 0.9rem;">${alert.message}</div>
                        <div class="alert-action" style="color: var(--text-secondary); font-size: 0.8125rem; margin-bottom: 0.5rem;">Recommended: ${alert.action}</div>
                        <div style="display: flex; gap: 0.375rem; flex-wrap: wrap;">
                            ${evidenceBtn}
                            <button onclick="handleExecutiveAction('assign', '${personId}', '${alert.message.replace(/'/g, "\\'")}')" style="padding: 0.25rem 0.5rem; border: 1px solid var(--primary); border-radius: 4px; background: var(--primary); color: white; cursor: pointer; font-size: 0.75rem;">
                                <i data-lucide="user-plus" style="width:12px;height:12px;"></i> Assign
                            </button>
                            <button onclick="handleExecutiveAction('dismiss', '${personId}', '${alert.message.replace(/'/g, "\\'")}')" style="padding: 0.25rem 0.5rem; border: 1px solid var(--card-border); border-radius: 4px; background: var(--card-bg); cursor: pointer; font-size: 0.75rem;">
                                <i data-lucide="x" style="width:12px;height:12px;"></i> Dismiss
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    function renderGroup(groupName, groupAlerts, groupIcon) {
        const groupId = `alertGroup_${containerId}_${groupName.replace(/\s+/g, '_')}`;
        return `
            <div style="margin-bottom: 1rem; border: 1px solid var(--card-border); border-radius: 8px; overflow: hidden;">
                <div onclick="window.toggleAlertGroup('${groupId}')" style="display: flex; justify-content: space-between; align-items: center; padding: 0.75rem 1rem; background: var(--lighter-gray); cursor: pointer;">
                    <span style="font-weight: 600; font-size: 0.9rem;"><i data-lucide="${groupIcon}" style="width:16px;height:16px;"></i> ${groupName} (${groupAlerts.length})</span>
                    <i data-lucide="chevron-down" id="${groupId}_icon" style="width:16px;height:16px; transition: transform 0.2s;"></i>
                </div>
                <div id="${groupId}" style="max-height: 0; overflow: hidden; transition: max-height 0.3s ease;">
                    <div style="padding: 0.75rem; max-height: 250px; overflow-y: auto;">
                        ${groupAlerts.map((a, i) => renderSingleAlert(a, i)).join('')}
                    </div>
                </div>
            </div>
        `;
    }

    if (mode === 'all') {
        alerts.forEach((alert, index) => {
            html += renderSingleAlert(alert, index);
        });
    } else if (mode === 'person') {
        Object.keys(byPerson).sort().forEach(name => {
            html += renderGroup(name, byPerson[name], 'user');
        });
    } else if (mode === 'project') {
        Object.keys(byProject).sort().forEach(name => {
            html += renderGroup(name === 'unknown' ? 'Unknown Project' : name.replace(/_/g, ' '), byProject[name], 'folder');
        });
    } else if (mode === 'client') {
        Object.keys(byClient).sort().forEach(name => {
            html += renderGroup(name === 'unknown' ? 'Unknown Client' : name.replace(/_/g, ' '), byClient[name], 'building-2');
        });
    }
    
    html += '</div>';
    container.innerHTML = html;
    if (!window.alertsExpandedState) window.alertsExpandedState = {};
    window.alertsExpandedState[containerId] = false;
    if (!window.lastAlertsData) window.lastAlertsData = {};
    window.lastAlertsData[containerId] = { alerts, heading, emptyMessage };
    refreshIcons();
}

function toggleAlerts(containerId = 'teamAlerts') {
    const list = document.getElementById(`alertsList_${containerId}`);
    const icon = document.getElementById(`alertsToggleIcon_${containerId}`);
    const text = document.getElementById(`alertsToggleText_${containerId}`);
    if (!list || !icon || !text) return;

    if (!window.alertsExpandedState) window.alertsExpandedState = {};
    window.alertsExpandedState[containerId] = !window.alertsExpandedState[containerId];

    if (window.alertsExpandedState[containerId]) {
        list.style.maxHeight = '2000px';
        text.textContent = 'Show Less';
        icon.style.transform = 'rotate(180deg)';
    } else {
        list.style.maxHeight = '300px';
        const count = list.querySelectorAll('.alert-item').length;
        text.textContent = `Show All (${count})`;
        icon.style.transform = 'rotate(0deg)';
    }

    refreshIcons();
}

function toggleTeamAlerts() {
    toggleAlerts('teamAlerts');
}

function handleExecutiveAction(action, personId, message) {
    const actions = {
        'assign': {
            title: 'Assign Task',
            prompt: 'Enter task details and assignee:',
            icon: 'user-plus',
            color: 'var(--primary)'
        },
        'schedule': {
            title: 'Schedule Meeting',
            prompt: 'Select meeting time and participants:',
            icon: 'calendar',
            color: 'var(--accent)'
        },
        'escalate': {
            title: 'Escalate Issue',
            prompt: 'Escalate to senior management?',
            icon: 'alert-triangle',
            color: 'var(--warning)'
        },
        'dismiss': {
            title: 'Dismiss Alert',
            prompt: 'Are you sure you want to dismiss this alert?',
            icon: 'x',
            color: 'var(--text-secondary)'
        }
    };
    
    const actionConfig = actions[action];
    
    // Create modal for action
    const modal = document.createElement('div');
    modal.style.cssText = 'position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; z-index: 1000;';
    modal.innerHTML = `
        <div style="background: var(--white); border-radius: 12px; padding: 2rem; max-width: 500px; width: 90%; box-shadow: var(--shadow-executive);">
            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1.5rem;">
                <i data-lucide="${actionConfig.icon}" style="width:24px;height:24px;color:${actionConfig.color};"></i>
                <h3 style="margin: 0;">${actionConfig.title}</h3>
            </div>
            <div style="background: var(--lighter-gray); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; font-size: 0.875rem;">
                <strong>Alert:</strong> ${message}
            </div>
            <div style="margin-bottom: 1.5rem;">
                <label style="display: block; font-weight: 500; margin-bottom: 0.5rem;">${actionConfig.prompt}</label>
                <textarea id="actionNotes" style="width: 100%; padding: 0.75rem; border: 1px solid var(--card-border); border-radius: 6px; font-size: 0.875rem; min-height: 100px; font-family: var(--font-sans);"></textarea>
            </div>
            <div style="display: flex; gap: 0.75rem; justify-content: flex-end;">
                <button onclick="this.closest('div[style*=fixed]').remove()" style="padding: 0.625rem 1.25rem; border: 1px solid var(--card-border); border-radius: 8px; background: var(--card-bg); cursor: pointer; font-size: 0.875rem;">Cancel</button>
                <button onclick="executeAction('${action}', '${personId}', document.getElementById('actionNotes').value); this.closest('div[style*=fixed]').remove();" style="padding: 0.625rem 1.25rem; border: none; border-radius: 8px; background: ${actionConfig.color}; color: white; cursor: pointer; font-size: 0.875rem; font-weight: 500;">Confirm</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
    refreshIcons();
}

function executeAction(action, personId, notes) {
    const actionMessages = {
        'assign': `✅ Task assigned to team member. Notes: ${notes || 'None'}`,
        'schedule': `📅 Meeting scheduled. Details: ${notes || 'To be confirmed'}`,
        'escalate': `⚠️ Issue escalated to senior management. Context: ${notes || 'See alert details'}`,
        'dismiss': `✓ Alert dismissed. Reason: ${notes || 'Acknowledged'}`
    };
    
    // Show success notification
    const notification = document.createElement('div');
    notification.style.cssText = 'position: fixed; top: 20px; right: 20px; background: var(--primary); color: white; padding: 1rem 1.5rem; border-radius: 8px; box-shadow: var(--shadow-executive); z-index: 1001; animation: slideIn 0.3s ease;';
    notification.innerHTML = `
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <i data-lucide="check-circle" style="width:20px;height:20px;"></i>
            <span>${actionMessages[action]}</span>
        </div>
    `;
    
    document.body.appendChild(notification);
    refreshIcons();
    
    // Log action (in production, this would call an API)
    console.log('Executive Action:', {
        action,
        personId,
        notes,
        timestamp: new Date().toISOString()
    });
    
    // Remove notification after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Export functions
window.toggleTeamAlerts = toggleTeamAlerts;
window.toggleAlerts = toggleAlerts;
window.handleExecutiveAction = handleExecutiveAction;
window.executeAction = executeAction;

window.setAlertGroupMode = function(containerId, mode) {
    if (!window.alertGroupMode) window.alertGroupMode = {};
    window.alertGroupMode[containerId] = mode;
    if (window.lastAlertsData && window.lastAlertsData[containerId]) {
        renderAlerts(window.lastAlertsData[containerId].alerts, containerId, window.lastAlertsData[containerId].heading, window.lastAlertsData[containerId].emptyMessage);
    }
};

window.toggleAlertGroup = function(groupId) {
    const el = document.getElementById(groupId);
    const icon = document.getElementById(groupId + '_icon');
    if (!el) return;
    if (el.style.maxHeight === '0px' || el.style.maxHeight === '') {
        el.style.maxHeight = '2000px';
        if (icon) icon.style.transform = 'rotate(180deg)';
    } else {
        el.style.maxHeight = '0px';
        if (icon) icon.style.transform = 'rotate(0deg)';
    }
};

function renderTeamMembers(members) {
    const container = document.getElementById('teamMembers');
    container.innerHTML = '';
    
    members.forEach(member => {
        const card = document.createElement('div');
        card.className = 'team-member-card';
        card.innerHTML = `
            <div class="team-member-name"><i data-lucide="user-circle" style="width:18px;height:18px;"></i> ${member.name}</div>
            <div class="team-member-role"><i data-lucide="briefcase" style="width:14px;height:14px;"></i> ${member.role}</div>
            <div class="team-member-metrics">
                <div class="team-member-metric">
                    <span class="label" title="Billability = inferred billable minutes / observed minutes (excludes unobserved)."><i data-lucide="percent" style="width:14px;height:14px;"></i> Billability:</span>
                    <span class="value">${member.billable_percent.toFixed(0)}%</span>
                </div>
                <div class="team-member-metric">
                    <span class="label" title="Observed hours reconstructed from digital signals; excludes unobserved intervals."><i data-lucide="clock" style="width:14px;height:14px;"></i> Hours:</span>
                    <span class="value">${member.hours.toFixed(1)}h</span>
                </div>
                <div class="team-member-metric">
                    <span class="label" title="Deep work blocks = sessions meeting heuristic focus criteria."><i data-lucide="flame" style="width:14px;height:14px;"></i> Deep Work:</span>
                    <span class="value">${member.deep_work_blocks || 0}</span>
                </div>
                <div class="team-member-metric">
                    <span class="label" title="Fragmented blocks = sessions with high context switching."><i data-lucide="alert-triangle" style="width:14px;height:14px;"></i> Fragmented:</span>
                    <span class="value">${member.fragmented_blocks || 0}</span>
                </div>
            </div>
        `;
        container.appendChild(card);
    });
    
    // Initialize Lucide icons after rendering
    refreshIcons();
}
