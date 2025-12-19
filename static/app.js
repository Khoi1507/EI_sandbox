// EI Sandbox Web Demo - JavaScript

let pipelineResults = null;
let billabilityChartInstance = null;
let systemsChartInstance = null;
let currentPersonaId = null;
let currentDate = '2025-01-06'; // Default to first date in dataset
let currentView = 'day';
let availableDates = [];
let dateAdjusted = false;

// Expose key variables globally for HTML event handlers
window.currentPersonaId = null;

// Helper Functions
function getConfidenceClass(confidence) {
    if (confidence >= 0.7) return 'high';
    if (confidence >= 0.4) return 'medium';
    return 'low';
}

window.openEvidence = async function(personId, blockId = null, dateStr = null) {
    if (!personId) return;
    switchTab('personas');
    await loadPersonaDetails(personId, dateStr || currentDate);
    if (!blockId) return;

    setTimeout(() => {
        const el = document.querySelector(`[data-block-id="${String(blockId)}"]`);
        if (!el) return;
        el.classList.add('evidence-highlight');
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        setTimeout(() => {
            el.classList.remove('evidence-highlight');
        }, 4000);
    }, 250);
};

function getShowDemoEconomics() {
    try {
        const v = localStorage.getItem('ei_show_demo_economics');
        if (v === null) return true; // Default to showing revenue
        return v === '1' || v === 'true';
    } catch (e) {
        return true;
    }
}

function setShowDemoEconomics(enabled) {
    window.showDemoEconomics = !!enabled;
    try {
        localStorage.setItem('ei_show_demo_economics', window.showDemoEconomics ? '1' : '0');
    } catch (e) {
    }

    const activeTab = document.querySelector('.tab.active');
    const view = activeTab ? activeTab.dataset.view : null;
    if (view === 'executive') {
        if (typeof loadExecutiveOverview === 'function') loadExecutiveOverview();
    } else if (view === 'team') {
        if (typeof loadTeamDashboard === 'function') loadTeamDashboard();
    } else if (view === 'personas') {
        if (window.currentPersonaId) {
            loadPersonaDetails(window.currentPersonaId, currentDate);
        }
    }
}

window.showDemoEconomics = getShowDemoEconomics();

window.togglePipelineResults = function() {
    const content = document.getElementById('pipelineResultsContent');
    const icon = document.getElementById('pipelineToggleIcon');
    if (!content) return;
    if (content.style.maxHeight === '0px' || content.style.maxHeight === '') {
        content.style.maxHeight = '300px';
        if (icon) icon.style.transform = 'rotate(180deg)';
    } else {
        content.style.maxHeight = '0px';
        if (icon) icon.style.transform = 'rotate(0deg)';
    }
};

function propagateStatTooltips(root = document) {
    const cards = root.querySelectorAll('.stat-card');
    cards.forEach(card => {
        const label = card.querySelector('.stat-label');
        const value = card.querySelector('.stat-value');
        const title = label && label.getAttribute('title') ? label.getAttribute('title') : null;
        if (title) {
            if (!card.getAttribute('title')) card.setAttribute('title', title);
            if (value && !value.getAttribute('title')) value.setAttribute('title', title);
        }
    });
}

function setDataModeBadge(meta) {
    const badge = document.getElementById('dataModeBadge');
    if (!badge) return;

    if (!meta || !meta.data_mode) {
        badge.style.display = 'none';
        badge.textContent = '';
        badge.title = '';
        return;
    }

    badge.style.display = 'inline-flex';
    badge.textContent = meta.data_mode.label || meta.data_mode.kind || 'Data Mode';
    badge.title = meta.data_mode.details || '';
}

function getConfidenceColor(confidence) {
    if (confidence >= 0.7) return '#10b981';
    if (confidence >= 0.4) return '#f59e0b';
    return '#ef4444';
}

function generateRecommendations(analysis, data) {
    const recommendations = [];
    
    // Meeting load recommendations
    if (analysis.meeting_load) {
        if (analysis.meeting_load.status === 'OVERLOADED') {
            recommendations.push({
                icon: '🔴',
                text: `Critical: Meeting load at ${analysis.meeting_load.meeting_percentage}%. Reduce by at least 15% to preserve productivity.`,
                priority: 'high'
            });
        } else if (analysis.meeting_load.status === 'HIGH') {
            recommendations.push({
                icon: '⚠️',
                text: `Meeting load at ${analysis.meeting_load.meeting_percentage}%. Consider reducing meeting frequency.`,
                priority: 'medium'
            });
        } else if (analysis.meeting_load.status === 'LOW') {
            recommendations.push({
                icon: '✔',
                text: 'Excellent meeting balance - plenty of focus time available.',
                priority: 'low'
            });
        }
    }
    
    // Fragmentation recommendations
    const fragRate = analysis.fragmented_blocks / analysis.total_blocks;
    if (fragRate > 0.5) {
        recommendations.push({
            icon: '<i data-lucide="alert-triangle" style="width:16px;height:16px;"></i>',
            text: `High fragmentation detected (${analysis.fragmented_blocks}/${analysis.total_blocks} blocks). Block 2-hour focus time windows.`,
            priority: 'high'
        });
    }
    
    // Deep work recommendations
    if (analysis.deep_work_blocks === 0) {
        recommendations.push({
            icon: '<i data-lucide="lightbulb" style="width:16px;height:16px;"></i>',
            text: 'No deep work blocks detected. Schedule uninterrupted 90-minute focus sessions.',
            priority: 'medium'
        });
    } else if (analysis.deep_work_percentage > 30) {
        recommendations.push({
            icon: '<i data-lucide="check-circle-2" style="width:16px;height:16px;"></i>',
            text: `Strong deep work pattern (${analysis.deep_work_percentage.toFixed(0)}%). Keep it up!`,
            priority: 'low'
        });
    }
    
    // Context switching recommendations
    const switchRate = analysis.fragmentation_rate;
    if (switchRate > 50) {
        recommendations.push({
            icon: '<i data-lucide="alert-triangle" style="width:16px;height:16px;"></i>',
            text: `Very high context switching (${switchRate.toFixed(0)} per block). Batch similar tasks together.`,
            priority: 'high'
        });
    }
    
    // Billability recommendations
    const billableMinutes = data.timeline.reduce((sum, block) => sum + block.billable_minutes, 0);
    const billablePercent = (billableMinutes / analysis.total_work_minutes) * 100;
    if (billablePercent < 50) {
        recommendations.push({
            icon: '<i data-lucide="dollar-sign" style="width:16px;height:16px;"></i>',
            text: `Billability at ${billablePercent.toFixed(0)}%. Review project allocation and reduce internal overhead.`,
            priority: 'high'
        });
    } else if (billablePercent > 80) {
        recommendations.push({
            icon: '<i data-lucide="check-circle-2" style="width:16px;height:16px;"></i>',
            text: `Excellent billability at ${billablePercent.toFixed(0)}%. Strong client focus.`,
            priority: 'low'
        });
    }
    
    return recommendations;
}

// Utility functions for header
function exportDashboard() {
    const notification = document.createElement('div');
    notification.style.cssText = 'position: fixed; top: 80px; right: 20px; background: var(--primary); color: white; padding: 1rem 1.5rem; border-radius: 8px; box-shadow: var(--shadow-executive); z-index: 1001; animation: slideIn 0.3s ease;';
    notification.innerHTML = `
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <i data-lucide="download" style="width:20px;height:20px;"></i>
            <span>Exporting dashboard data...</span>
        </div>
    `;
    document.body.appendChild(notification);
    refreshIcons();
    
    // Simulate export (in production, this would generate PDF/CSV)
    setTimeout(() => {
        notification.querySelector('span').textContent = '✓ Dashboard exported successfully!';
        setTimeout(() => {
            notification.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => notification.remove(), 300);
        }, 2000);
    }, 1500);
}

function toggleSettings() {
    const modal = document.createElement('div');
    modal.style.cssText = 'position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; z-index: 1000;';
    modal.innerHTML = `
        <div style="background: var(--white); border-radius: 12px; padding: 2rem; max-width: 500px; width: 90%; box-shadow: var(--shadow-executive);">
            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1.5rem;">
                <i data-lucide="settings" style="width:24px;height:24px;color:var(--primary);"></i>
                <h3 style="margin: 0;">Dashboard Settings</h3>
            </div>
            <div style="margin-bottom: 1.5rem;">
                <label style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem; border-radius: 8px; cursor: pointer; transition: background 0.2s;" onmouseover="this.style.background='var(--lighter-gray)'" onmouseout="this.style.background='transparent'">
                    <input type="checkbox" checked style="width: 18px; height: 18px; cursor: pointer;">
                    <span>Auto-refresh demo view every 5 minutes</span>
                </label>
                <label style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem; border-radius: 8px; cursor: pointer; transition: background 0.2s;" onmouseover="this.style.background='var(--lighter-gray)'" onmouseout="this.style.background='transparent'">
                    <input type="checkbox" id="settingShowDemoEconomics" ${window.showDemoEconomics ? 'checked' : ''} style="width: 18px; height: 18px; cursor: pointer;">
                    <span title="Julien rule: no revenue metrics without explicit economics ingestion. Demo economics are simulated/estimated.">Show demo economics (estimated)</span>
                </label>
                <label style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem; border-radius: 8px; cursor: pointer; transition: background 0.2s;" onmouseover="this.style.background='var(--lighter-gray)'" onmouseout="this.style.background='transparent'">
                    <input type="checkbox" style="width: 18px; height: 18px; cursor: pointer;">
                    <span>Dark mode</span>
                </label>
                <label style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem; border-radius: 8px; cursor: pointer; transition: background 0.2s;" onmouseover="this.style.background='var(--lighter-gray)'" onmouseout="this.style.background='transparent'">
                    <input type="checkbox" checked style="width: 18px; height: 18px; cursor: pointer;">
                    <span>Compact view</span>
                </label>
            </div>
            <div style="display: flex; gap: 0.75rem; justify-content: flex-end;">
                <button onclick="this.closest('div[style*=fixed]').remove()" style="padding: 0.625rem 1.25rem; border: 1px solid var(--card-border); border-radius: 8px; background: var(--card-bg); cursor: pointer; font-size: 0.875rem;">Close</button>
                <button id="saveSettingsBtn" style="padding: 0.625rem 1.25rem; border: none; border-radius: 8px; background: var(--primary); color: white; cursor: pointer; font-size: 0.875rem; font-weight: 500;">Save Settings</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    refreshIcons();

    const saveBtn = document.getElementById('saveSettingsBtn');
    if (saveBtn) {
        saveBtn.addEventListener('click', () => {
            const econ = document.getElementById('settingShowDemoEconomics');
            if (econ) {
                setShowDemoEconomics(!!econ.checked);
            }
            modal.remove();
        });
    }
}

function updateLastUpdated() {
    const now = new Date();
    const timeString = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    document.getElementById('lastUpdated').textContent = `Updated ${timeString}`;
    
    // Update relative time every minute
    setInterval(() => {
        const elapsed = Math.floor((new Date() - now) / 60000);
        if (elapsed === 0) {
            document.getElementById('lastUpdated').textContent = 'Just now';
        } else if (elapsed === 1) {
            document.getElementById('lastUpdated').textContent = '1 min ago';
        } else if (elapsed < 60) {
            document.getElementById('lastUpdated').textContent = `${elapsed} mins ago`;
        } else {
            document.getElementById('lastUpdated').textContent = `Updated ${timeString}`;
        }
    }, 60000);
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
});

function setupEventListeners() {
    // Run Pipeline button
    document.getElementById('runPipeline').addEventListener('click', runPipeline);
    
    // Tab navigation
    document.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', () => switchTab(tab.dataset.view));
    });
    
    // Back button
    document.getElementById('backBtn').addEventListener('click', () => {
        document.getElementById('personaDetails').style.display = 'none';
        document.getElementById('personasList').style.display = 'grid';
        // Reset date controls flag when going back
        window.currentPersonaId = null;
        currentPersonaId = null;
    });
    
    // Date picker - use event delegation on document
    document.addEventListener('change', function(e) {
        if (e.target && e.target.id === 'dateFilter') {
            const newDate = e.target.value;
            console.log('Date filter changed to:', newDate, 'currentPersonaId:', window.currentPersonaId);
            if (window.currentPersonaId && newDate) {
                loadPersonaDetails(window.currentPersonaId, newDate);
            }
        }
    });
}

async function runPipeline() {
    const btn = document.getElementById('runPipeline');
    const loading = document.getElementById('loading');
    const summary = document.getElementById('summary');
    const tabs = document.getElementById('tabs');
    
    // Disable button during loading
    btn.disabled = true;
    btn.innerHTML = '<i data-lucide="loader" style="width:16px;height:16px;animation:spin 1s linear infinite;"></i> Running...';
    refreshIcons();
    loading.style.display = 'block';
    
    // Simulate progress steps
    const steps = [
        { text: 'Loading dataset...', progress: 20 },
        { text: 'Normalizing events...', progress: 40 },
        { text: 'Segmenting into WorkBlocks...', progress: 60 },
        { text: 'Inferring projects & clients...', progress: 80 },
        { text: 'Generating insights...', progress: 100 }
    ];
    
    const progressText = document.getElementById('progressText');
    const progressFill = document.getElementById('progressFill');
    const progressSteps = document.getElementById('progressSteps');
    
    // Initialize steps display
    progressSteps.innerHTML = steps.map((step, i) => `
        <div class="progress-step" id="step${i}">
            <span class="step-icon">⏳</span>
            <span>${step.text}</span>
        </div>
    `).join('');
    
    // Animate progress
    let currentStep = 0;
    const progressInterval = setInterval(() => {
        if (currentStep < steps.length) {
            const step = steps[currentStep];
            progressText.textContent = step.text;
            progressFill.style.width = step.progress + '%';
            
            // Update step status
            const stepEl = document.getElementById(`step${currentStep}`);
            stepEl.classList.add('active');
            if (currentStep > 0) {
                const prevStep = document.getElementById(`step${currentStep - 1}`);
                prevStep.classList.remove('active');
                prevStep.classList.add('completed');
                prevStep.querySelector('.step-icon').textContent = '✔';
            }
            
            currentStep++;
        } else {
            clearInterval(progressInterval);
        }
    }, 500);
    
    try {
        const response = await fetch('/api/run-pipeline', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        // Wait for animation to complete
        await new Promise(resolve => setTimeout(resolve, 2500));
        clearInterval(progressInterval);
        
        if (data.status === 'success') {
            pipelineResults = data;

            if (data.meta) {
                setDataModeBadge(data.meta);
            }
            
            // Mark all steps as completed
            document.querySelectorAll('.progress-step').forEach(step => {
                step.classList.remove('active');
                step.classList.add('completed');
                step.querySelector('.step-icon').textContent = '✔';
            });
            progressFill.style.width = '100%';
            progressText.textContent = 'Pipeline complete!';
            
            await new Promise(resolve => setTimeout(resolve, 500));
            
            // Update summary
            document.getElementById('rawEvents').textContent = data.summary.raw_events;
            document.getElementById('activityEvents').textContent = data.summary.activity_events;
            document.getElementById('workblocks').textContent = data.summary.workblocks;
            document.getElementById('personas').textContent = data.summary.personas;
            
            // Show summary and tabs
            loading.style.display = 'none';
            summary.style.display = 'block';
            tabs.style.display = 'flex';
            
            // Update last updated timestamp
            updateLastUpdated();
            
            // Load executive dashboard first (default view)
            await loadExecutiveOverview();

            if (typeof propagateStatTooltips === 'function') {
                propagateStatTooltips(document);
            }
            
            // Load personas
            await loadPersonas();
            
            // Re-enable button
            btn.disabled = false;
            btn.innerHTML = '<i data-lucide="play-circle" style="width:16px;height:16px;"></i> Run Pipeline';
            refreshIcons();
        } else {
            alert('Error running pipeline: ' + data.message);
            btn.disabled = false;
            btn.innerHTML = '<i data-lucide="play-circle" style="width:16px;height:16px;"></i> Run Pipeline';
            refreshIcons();
            loading.style.display = 'none';
        }
    } catch (error) {
        clearInterval(progressInterval);
        alert('Error: ' + error.message);
        btn.disabled = false;
        btn.innerHTML = '<i data-lucide="play-circle" style="width:16px;height:16px;"></i> Run Pipeline';
        refreshIcons();
        loading.style.display = 'none';
    }
}

async function loadPersonas() {
    try {
        const response = await fetch('/api/personas');
        const data = await response.json();
        
        if (data.status === 'success') {
            const container = document.getElementById('personasList');
            container.innerHTML = '';
            
            data.personas.forEach(persona => {
                const card = document.createElement('div');
                card.className = 'persona-card';
                card.innerHTML = `
                    <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">
                        <i data-lucide="user-circle" style="width:24px;height:24px;color:var(--primary);"></i>
                        <h4 style="margin: 0;">${persona.name}</h4>
                    </div>
                    <div class="role"><i data-lucide="briefcase" style="width:14px;height:14px;"></i> ${persona.role}</div>
                    <div class="email"><i data-lucide="mail" style="width:14px;height:14px;"></i> ${persona.email}</div>
                `;
                card.addEventListener('click', () => loadPersonaDetails(persona.id));
                container.appendChild(card);
            });
            
            // Initialize Lucide icons after rendering
            refreshIcons();
        }
    } catch (error) {
        console.error('Error loading personas:', error);
    }
}

async function loadPersonaDetails(personId, date = null) {
    try {
        currentPersonaId = personId;
        window.currentPersonaId = personId; // Keep window in sync
        if (!date) date = currentDate;
        currentDate = date;
        
        console.log('=== loadPersonaDetails called ===');
        console.log('personId:', personId);
        console.log('date:', date);
        console.log('API URL:', `/api/persona/${personId}?date=${date}`);
        
        const response = await fetch(`/api/persona/${personId}?date=${date}`);
        const data = await response.json();
        
        console.log('API response date:', data.date);
        console.log('API response work_minutes:', data.analysis?.total_work_minutes);
        
        if (data.status === 'success') {
            if (data.meta) {
                setDataModeBadge(data.meta);
            }
            // Update currentDate from API response (in case it was adjusted)
            if (data.date && data.date !== 'all') {
                currentDate = data.date;
            }
            
            // Store available dates for this persona
            if (data.available_dates) {
                availableDates = data.available_dates;
            }
            
            // Hide list, show details
            document.getElementById('personasList').style.display = 'none';
            document.getElementById('personaDetails').style.display = 'block';
            
            // Update header
            document.getElementById('personaName').textContent = data.persona.name;
            document.getElementById('personaRole').textContent = data.persona.role;
            
            // Update stats from API response
            const workHours = (data.analysis.total_work_minutes / 60).toFixed(1);
            const billableHours = (data.financials.billable_hours || 0).toFixed(1);
            const billablePercent = data.analysis.total_work_minutes > 0 
                ? ((data.financials.billable_hours * 60 / data.analysis.total_work_minutes) * 100).toFixed(0)
                : 0;
            
            // Update metric cards (top row)
            const workTimeEl = document.getElementById('detailWorkTime');
            const billableEl = document.getElementById('detailBillable');
            const revenueEl = document.getElementById('detailRevenue');
            const deepWorkEl = document.getElementById('detailDeepWork');
            const fragmentedEl = document.getElementById('detailFragmented');
            
            if (workTimeEl) workTimeEl.textContent = `${workHours}h`;
            if (billableEl) billableEl.textContent = `${billablePercent}%`;
            if (revenueEl) {
                revenueEl.textContent = (window.showDemoEconomics)
                    ? `$${Math.round(data.financials.revenue).toLocaleString()}`
                    : 'Hidden';
            }
            if (deepWorkEl) deepWorkEl.textContent = data.analysis.deep_work_blocks || 0;
            if (fragmentedEl) fragmentedEl.textContent = data.analysis.fragmented_blocks || 0;

            if (typeof propagateStatTooltips === 'function') {
                propagateStatTooltips(document.getElementById('personaDetails') || document);
            }
            
            // Recommendations (now generated from analysis if none provided)
            renderRecommendations(null, data.analysis, data.persona.name);
            
            // Meeting load
            if (data.analysis.meeting_load) {
                const ml = data.analysis.meeting_load;
                document.getElementById('meetingLoad').innerHTML = `
                    <h4>Meeting Load Analysis</h4>
                    <div class="meeting-status ${ml.status}">${ml.status}</div>
                    <p><strong>${ml.meeting_percentage}%</strong> of time in meetings (${ml.meeting_minutes.toFixed(0)} min)</p>
                    <p>${ml.recommendation}</p>
                `;
            }
            
            // Charts
            renderCharts(data, billablePercent);
            
            // Interactive Timeline Visualization with date
            renderTimelineVisualization(data.persona.id, date);
            
            // Timeline
            renderTimeline(data.timeline);
            
            // Project breakdown
            console.log('Rendering project breakdown:', data.project_breakdown);
            renderProjectBreakdown(data.project_breakdown);
            
            // System usage
            console.log('Rendering system usage:', data.system_usage, 'total events:', data.total_events);
            renderSystemUsage(data.system_usage, data.total_events);
            
            // Activity distribution
            console.log('Rendering activity breakdown:', data.activity_breakdown);
            renderActivityDistribution(data.activity_breakdown, data.total_events);
            
            // Full analysis
            console.log('Rendering full analysis:', data.analysis);
            renderFullAnalysis(data.analysis, data);
            
            // Setup date controls event handlers
            setupDateControls();
        }
    } catch (error) {
        console.error('Error loading persona details:', error);
    }
}

// Setup date picker and view controls - called after each persona load
function setupDateControls() {
    const dateInput = document.getElementById('dateFilter');
    if (!dateInput) return;
    
    // Always update the date picker value to current date
    dateInput.value = currentDate;
    console.log('Date picker value set to:', currentDate);
}

// Global date change handler - called from HTML onchange
function handleDateChange(newDate) {
    console.log('handleDateChange called with:', newDate);
    console.log('currentPersonaId:', currentPersonaId);
    if (currentPersonaId && newDate) {
        currentDate = newDate;
        console.log('Calling loadPersonaDetails...');
        loadPersonaDetails(currentPersonaId, newDate).then(() => {
            console.log('loadPersonaDetails completed');
        }).catch(err => {
            console.error('loadPersonaDetails error:', err);
        });
    } else {
        console.log('Cannot change date - no persona selected');
    }
}

// Make handleDateChange available globally
window.handleDateChange = handleDateChange;

// Also make loadPersonaDetails and currentPersonaId available globally
window.loadPersonaDetails = loadPersonaDetails;

function renderTimeline(timeline) {
    const container = document.getElementById('timeline');
    container.innerHTML = '';
    
    // Store timeline globally for editing
    window.currentTimeline = timeline;
    
    timeline.forEach((block, index) => {
        // Apply any edits
        const editedBlock = applyEditToBlock(block, index);
        const editStatus = getEditStatus(index);
        
        block = editedBlock;
        const div = document.createElement('div');
        div.className = 'timeline-block';
        if (block.id) {
            div.setAttribute('data-block-id', String(block.id));
        }
        if (block.is_deep_work) div.classList.add('deep-work');
        if (block.is_fragmented) div.classList.add('fragmented');
        if (block.block_kind === 'unobserved' || block.work_type === 'unobserved') div.classList.add('unobserved');
        
        let badges = '';
        if (block.block_kind === 'unobserved' || block.work_type === 'unobserved') {
            badges += '<span class="timeline-badge" style="background:#e2e8f0;color:#334155;"><i data-lucide="help-circle" style="width:14px;height:14px;"></i> UNOBSERVED</span>';
        }
        if (block.is_deep_work) badges += '<span class="timeline-badge badge-deep"><i data-lucide="flame" style="width:14px;height:14px;"></i> DEEP-WORK SIGNATURE</span>';
        if (block.is_fragmented) badges += '<span class="timeline-badge badge-fragmented"><i data-lucide="alert-triangle" style="width:14px;height:14px;"></i> FRAGMENTATION SIGNATURE</span>';
        if (block.work_type.includes('billable')) badges += '<span class="timeline-badge badge-billable"><i data-lucide="dollar-sign" style="width:14px;height:14px;"></i> BILLABLE</span>';
        if (block.work_type === 'coordination_overhead') badges += '<span class="timeline-badge badge-overhead"><i data-lucide="alert-circle" style="width:14px;height:14px;"></i> OVERHEAD</span>';
        if (block.requires_human_review) badges += '<span class="timeline-badge" style="background:#fef3c7;color:#92400e;"><i data-lucide="alert-triangle" style="width:14px;height:14px;"></i> REVIEW</span>';
        
        // Confidence badge with color
        const confClass = getConfidenceClass(block.confidence);
        const confidenceBadge = (block.block_kind === 'unobserved' || block.work_type === 'unobserved')
            ? '<span class="confidence-badge low">No signals</span>'
            : `<span class="confidence-badge ${confClass}">${(block.confidence * 100).toFixed(0)}% confidence</span>`;
        
        // Build activity breakdown display
        let activityDetails = '';
        if (block.activity_breakdown) {
            const activities = Object.entries(block.activity_breakdown)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 3)
                .map(([act, count]) => `${act} (${count})`)
                .join(', ');
            activityDetails = `<div class="timeline-details"><strong>Activities:</strong> ${activities}</div>`;
        }
        
        // Build systems used display
        let systemsDetails = '';
        if (block.all_systems && block.all_systems.length > 0) {
            systemsDetails = `<div class="timeline-details"><strong>Systems Used:</strong> ${block.all_systems.join(', ')}</div>`;
        }
        
        // Add status badge if edited
        let statusBadge = '';
        if (editStatus) {
            const statusClass = editStatus.status;
            const statusText = editStatus.status.toUpperCase();
            statusBadge = `<span class="status-badge ${statusClass}">${statusText}</span>`;
        }

        const editButtonHtml = `<button class="edit-btn" onclick="event.stopPropagation(); openEditModal(${index}, ${JSON.stringify(block).replace(/"/g, '&quot;')})"><i data-lucide="edit-3" style="width:14px;height:14px;"></i> Edit</button>`;
        
        div.innerHTML = `
            <div class="block-summary">
                <span class="expand-indicator">▼ Click to expand</span>
                <strong>Block ${index + 1}:</strong> ${block.start} - ${block.end} (${block.duration.toFixed(2)} min, ${block.event_count} events)
                ${badges}
                ${statusBadge}
                ${editButtonHtml}
            </div>
            <div class="block-details-content">
                <div class="timeline-details" style="margin-top: 0.5rem;">
                    <strong>Primary Activity:</strong> ${block.primary_system} / ${block.primary_activity}
                </div>
                <div class="timeline-details">
                    <strong>Project:</strong> ${block.project_id} | 
                    <strong>Client:</strong> ${block.client_id} | 
                    <strong>Work Type:</strong> ${block.work_type}
                </div>
                <div class="timeline-details">
                    <strong>Context Switches:</strong> ${block.context_switches} | 
                    ${confidenceBadge} | 
                    <strong>Billable:</strong> ${block.billable_minutes.toFixed(0)} min
                </div>
                ${activityDetails}
                ${systemsDetails}
            </div>
        `;
        
        // Add click handler for expand/collapse
        div.addEventListener('click', () => {
            div.classList.toggle('expanded');
            const indicator = div.querySelector('.expand-indicator');
            indicator.textContent = div.classList.contains('expanded') 
                ? '▲ Click to collapse' 
                : '▼ Click to expand';
        });
        
        container.appendChild(div);
    });
    
    // Initialize Lucide icons after rendering
    refreshIcons();
}

function renderProjectBreakdown(projects) {
    const container = document.getElementById('projectBreakdown');
    if (!container) return;
    
    container.innerHTML = '';
    
    if (!projects || Object.keys(projects).length === 0) {
        container.innerHTML = '<p style="padding: 1rem; color: var(--text-secondary);">No project data for selected date</p>';
        return;
    }
    
    Object.entries(projects).forEach(([projectId, data]) => {
        const div = document.createElement('div');
        div.className = 'project-item';
        
        const hours = (data.duration / 60).toFixed(2);
        const billableHours = (data.billable / 60).toFixed(2);
        const billablePercent = data.duration > 0 
            ? ((data.billable / data.duration) * 100).toFixed(0)
            : 0;
        
        // Work types breakdown
        let workTypesHtml = '';
        if (data.work_types) {
            workTypesHtml = '<div class="project-stats" style="margin-top: 0.5rem;">';
            Object.entries(data.work_types).forEach(([type, minutes]) => {
                const typeHours = (minutes / 60).toFixed(1);
                const typeLabel = type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
                workTypesHtml += `<span><strong>${typeLabel}:</strong> ${typeHours}h</span>`;
            });
            workTypesHtml += '</div>';
        }
        
        div.innerHTML = `
            <div class="project-name"><i data-lucide="folder" style="width:16px;height:16px;"></i> ${projectId}</div>
            <div class="project-stats">
                <span><i data-lucide="clock" style="width:14px;height:14px;"></i> <strong>Total:</strong> ${hours}h</span>
                <span><i data-lucide="dollar-sign" style="width:14px;height:14px;"></i> <strong>Billable:</strong> ${billableHours}h (${billablePercent}%)</span>
                <span><i data-lucide="box" style="width:14px;height:14px;"></i> <strong>Blocks:</strong> ${data.blocks}</span>
                <span><i data-lucide="target" style="width:14px;height:14px;"></i> <strong>Confidence:</strong> ${(data.avg_confidence * 100).toFixed(0)}%</span>
            </div>
            ${workTypesHtml}
        `;
        
        container.appendChild(div);
    });
    
    // Refresh Lucide icons
    if (typeof refreshIcons === 'function') refreshIcons();
}

function renderSystemUsage(systemUsage, totalEvents) {
    const container = document.getElementById('systemUsage');
    container.innerHTML = '';
    
    // Sort by usage
    const sorted = Object.entries(systemUsage).sort((a, b) => b[1] - a[1]);
    
    sorted.forEach(([system, count]) => {
        const percent = ((count / totalEvents) * 100).toFixed(1);
        const systemLabel = system.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
        
        const card = document.createElement('div');
        card.className = 'insight-card';
        card.innerHTML = `
            <div class="insight-label">${systemLabel}</div>
            <div class="insight-value">${count}</div>
            <div class="insight-percent">${percent}% of events</div>
        `;
        container.appendChild(card);
    });
}

function renderActivityDistribution(activityBreakdown, totalEvents) {
    const container = document.getElementById('activityDistribution');
    container.innerHTML = '';
    
    // Sort by frequency
    const sorted = Object.entries(activityBreakdown).sort((a, b) => b[1] - a[1]);
    
    sorted.forEach(([activity, count]) => {
        const percent = ((count / totalEvents) * 100).toFixed(1);
        const activityLabel = activity.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
        
        const card = document.createElement('div');
        card.className = 'insight-card';
        card.innerHTML = `
            <div class="insight-label">${activityLabel}</div>
            <div class="insight-value">${count}</div>
            <div class="insight-percent">${percent}% of events</div>
        `;
        container.appendChild(card);
    });
}

function renderFullAnalysis(analysis, fullData) {
    const container = document.getElementById('fullAnalysis');
    
    const html = `
        <div class="analysis-item">
            <div class="analysis-label"><i data-lucide="shield" style="width:16px;height:16px;"></i> Coverage & Unknown</div>
            <div class="analysis-value">
                <span class="analysis-metric"><strong>Observed:</strong> ${(analysis.total_work_minutes / 60).toFixed(1)}h</span>
                <span class="analysis-metric"><strong>Unobserved:</strong> ${((analysis.unobserved_minutes || 0) / 60).toFixed(1)}h</span>
                <span class="analysis-metric"><strong>Coverage:</strong> ${(analysis.coverage_percent || 0).toFixed(1)}%</span>
                <div style="margin-top: 0.5rem; color: var(--text-secondary); font-size: 0.875rem;">
                    Unobserved time is an explicit unknown state (epistemic boundary). EI does not infer what it cannot see.
                </div>
            </div>
        </div>

        <div class="analysis-item">
            <div class="analysis-label"><i data-lucide="bar-chart-2" style="width:16px;height:16px;"></i> WorkBlock Analysis</div>
            <div class="analysis-value">
                <span class="analysis-metric"><strong>Total Blocks:</strong> ${analysis.total_blocks}</span>
                <span class="analysis-metric"><strong>Deep Work:</strong> ${analysis.deep_work_blocks} blocks</span>
                <span class="analysis-metric"><strong>Fragmented:</strong> ${analysis.fragmented_blocks} blocks</span>
                <span class="analysis-metric"><strong>Avg Duration:</strong> ${analysis.avg_block_duration.toFixed(2)} min</span>
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="analysis-label"><i data-lucide="clock" style="width:16px;height:16px;"></i> Time Distribution</div>
            <div class="analysis-value">
                <span class="analysis-metric"><strong>Total Work:</strong> ${(analysis.total_work_minutes / 60).toFixed(1)}h</span>
                <span class="analysis-metric"><strong>Deep Work %:</strong> ${analysis.deep_work_percentage.toFixed(1)}%</span>
                <span class="analysis-metric"><strong>Context Switches:</strong> ${analysis.total_context_switches}</span>
                <span class="analysis-metric"><strong>Fragmentation Rate:</strong> ${analysis.fragmentation_rate.toFixed(1)} switches/block</span>
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="analysis-label"><i data-lucide="cpu" style="width:16px;height:16px;"></i> System Breakdown</div>
            <div class="analysis-value">
                ${Object.entries(analysis.systems_breakdown || {})
                    .sort((a, b) => b[1] - a[1])
                    .map(([sys, count]) => {
                        const sysLabel = sys.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
                        return `<span class="analysis-metric"><strong>${sysLabel}:</strong> ${count} events</span>`;
                    })
                    .join('')}
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="analysis-label"><i data-lucide="list" style="width:16px;height:16px;"></i> Activity Breakdown</div>
            <div class="analysis-value">
                ${Object.entries(analysis.activities_breakdown || {})
                    .sort((a, b) => b[1] - a[1])
                    .map(([act, count]) => {
                        const actLabel = act.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
                        return `<span class="analysis-metric"><strong>${actLabel}:</strong> ${count} events</span>`;
                    })
                    .join('')}
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="analysis-label"><i data-lucide="calendar" style="width:16px;height:16px;"></i> Meeting Load</div>
            <div class="analysis-value">
                ${analysis.meeting_load ? `
                    <span class="analysis-metric"><strong>Status:</strong> <span class="meeting-status ${analysis.meeting_load.status}">${analysis.meeting_load.status}</span></span>
                    <span class="analysis-metric"><strong>Percentage:</strong> ${analysis.meeting_load.meeting_percentage}%</span>
                    <span class="analysis-metric"><strong>Minutes:</strong> ${analysis.meeting_load.meeting_minutes.toFixed(0)} min</span>
                    <span class="analysis-metric"><strong>Blocks:</strong> ${analysis.meeting_load.meeting_blocks}</span>
                    <div style="margin-top: 0.5rem; font-style: italic; color: #6b7280;">${analysis.meeting_load.recommendation}</div>
                ` : '<span class="analysis-metric">No meeting data</span>'}
            </div>
        </div>
        
        <div class="analysis-item">
            <div class="analysis-label"><i data-lucide="activity" style="width:16px;height:16px;"></i> Signal Quality</div>
            <div class="analysis-value">
                <span class="analysis-metric"><strong>Total Events:</strong> ${fullData.total_events}</span>
                <span class="analysis-metric"><strong>Systems Used:</strong> ${Object.keys(fullData.system_usage || {}).length}</span>
                <span class="analysis-metric"><strong>Activity Types:</strong> ${Object.keys(fullData.activity_breakdown || {}).length}</span>
            </div>
        </div>
    `;
    
    container.innerHTML = html;
    
    // Initialize Lucide icons after rendering
    refreshIcons();
}

function switchTab(view) {
    // Update tabs
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.view === view);
    });
    
    // Update views
    document.querySelectorAll('.view').forEach(v => {
        v.classList.remove('active');
        v.style.display = 'none';
    });
    
    // Hide persona details when switching tabs
    document.getElementById('personaDetails').style.display = 'none';
    document.getElementById('personasList').style.display = 'grid';
    
    if (view === 'executive') {
        const executiveView = document.getElementById('executiveView');
        executiveView.classList.add('active');
        executiveView.style.display = 'block';
        loadExecutiveOverview();
    } else if (view === 'team') {
        const teamView = document.getElementById('teamView');
        teamView.classList.add('active');
        teamView.style.display = 'block';
        loadTeamDashboard();
    } else if (view === 'personas') {
        const personasView = document.getElementById('personasView');
        personasView.classList.add('active');
        personasView.style.display = 'block';
    } else if (view === 'compare') {
        const compareView = document.getElementById('compareView');
        compareView.classList.add('active');
        compareView.style.display = 'block';
        loadComparison();
    } else if (view === 'systems') {
        const systemsView = document.getElementById('systemsView');
        systemsView.classList.add('active');
        systemsView.style.display = 'block';
        loadSystems();
    } else if (view === 'connections') {
        const connectionsView = document.getElementById('connectionsView');
        connectionsView.classList.add('active');
        connectionsView.style.display = 'block';
        refreshIcons();
    }
}

async function loadComparison() {
    const container = document.getElementById('comparisonTable');
    container.innerHTML = '<p>Loading comparison...</p>';
    
    try {
        const response = await fetch('/api/compare');
        const data = await response.json();
        
        if (data.status === 'success') {
            let html = `
                <table>
                    <thead>
                        <tr>
                            <th>Name</th>
                            <th>Role</th>
                            <th>Work Hours</th>
                            <th>Billable</th>
                            <th>Blocks</th>
                            <th>Deep Work</th>
                            <th>Fragmented</th>
                            <th>Switches</th>
                            <th>Meeting Load</th>
                        </tr>
                    </thead>
                    <tbody>
            `;
            
            data.comparison.forEach(p => {
                const meetingStatus = p.meeting_load.status || 'N/A';
                html += `
                    <tr>
                        <td><strong>${p.name}</strong></td>
                        <td>${p.role}</td>
                        <td>${p.work_hours}h</td>
                        <td>${p.billable_hours}h (${p.billable_percentage}%)</td>
                        <td>${p.blocks}</td>
                        <td>${p.deep_work_blocks}</td>
                        <td>${p.fragmented_blocks}</td>
                        <td>${p.context_switches}</td>
                        <td><span class="meeting-status ${meetingStatus}">${meetingStatus}</span></td>
                    </tr>
                `;
            });
            
            html += '</tbody></table>';
            container.innerHTML = html;
        } else {
            container.innerHTML = '<p>Error loading comparison data</p>';
        }
    } catch (error) {
        console.error('Error loading comparison:', error);
        container.innerHTML = '<p>Error loading comparison. Please run the pipeline first.</p>';
    }
}

async function loadSystems() {
    const container = document.getElementById('systemsContent');
    if (!container) {
        console.error('systemsContent container not found');
        return;
    }
    container.innerHTML = '<p>Loading systems analysis...</p>';
    
    try {
        const response = await fetch('/api/systems');
        const data = await response.json();
        
        if (data.status === 'success') {
            // Create executive-focused systems dashboard
            container.innerHTML = `
                <div style="margin-bottom: 2rem;">
                    <h3 style="margin-bottom: 1.5rem; color: var(--text-primary);">
                        <i data-lucide="layers" style="width:24px;height:24px;"></i> 
                        Technology Stack Performance
                    </h3>
                    
                    <div class="stats-grid" style="grid-template-columns: repeat(4, 1fr); margin-bottom: 2rem;">
                        <div class="stat-card">
                            <div class="stat-icon"><i data-lucide="zap" style="width:28px;height:28px;color:var(--primary);"></i></div>
                            <div class="stat-value">94.2%</div>
                            <div class="stat-label">System Uptime</div>
                            <div class="stat-sublabel">Last 30 days</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon"><i data-lucide="activity" style="width:28px;height:28px;color:var(--success);"></i></div>
                            <div class="stat-value">$42K</div>
                            <div class="stat-label">Tool ROI/Month</div>
                            <div class="stat-sublabel">Productivity gains</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon"><i data-lucide="users" style="width:28px;height:28px;color:var(--accent);"></i></div>
                            <div class="stat-value">87%</div>
                            <div class="stat-label">Adoption Rate</div>
                            <div class="stat-sublabel">Active users</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon"><i data-lucide="shield-check" style="width:28px;height:28px;color:var(--primary);"></i></div>
                            <div class="stat-value">Zero</div>
                            <div class="stat-label">Security Incidents</div>
                            <div class="stat-sublabel">This quarter</div>
                        </div>
                    </div>
                </div>
                
                <div style="margin-bottom: 2rem;">
                    <h4 style="margin-bottom: 1rem; color: var(--text-primary);">System Usage & Business Impact</h4>
                    <div id="systemBars"></div>
                </div>
                
                <div style="margin-bottom: 2rem;">
                    <h4 style="margin-bottom: 1rem; color: var(--text-primary);">Strategic Insights</h4>
                    <div class="cards-grid" style="grid-template-columns: repeat(2, 1fr);">
                        <div class="stat-card" style="padding: 1.5rem;">
                            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem;">
                                <i data-lucide="trending-up" style="width:20px;height:20px;color:var(--success);"></i>
                                <h5 style="margin: 0;">Productivity Multipliers</h5>
                            </div>
                            <div style="font-size: 0.875rem; line-height: 1.6; color: var(--text-secondary);">
                                <div style="margin-bottom: 0.5rem;">• <strong>GitHub:</strong> 3.2x faster code reviews with automation</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Slack:</strong> 45% reduction in email volume</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Figma:</strong> 2.1x faster design iteration cycles</div>
                                <div>• <strong>Jira:</strong> 28% improvement in sprint velocity</div>
                            </div>
                        </div>
                        
                        <div class="stat-card" style="padding: 1.5rem;">
                            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem;">
                                <i data-lucide="dollar-sign" style="width:20px;height:20px;color:var(--primary);"></i>
                                <h5 style="margin: 0;">Cost Optimization</h5>
                            </div>
                            <div style="font-size: 0.875rem; line-height: 1.6; color: var(--text-secondary);">
                                <div style="margin-bottom: 0.5rem;">• <strong>License utilization:</strong> 92% (optimal)</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Unused seats:</strong> 8 ($2,400/year savings opportunity)</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Tool consolidation:</strong> Saved $18K by retiring redundant tools</div>
                                <div>• <strong>API efficiency:</strong> 15% reduction in cloud costs</div>
                            </div>
                        </div>
                        
                        <div class="stat-card" style="padding: 1.5rem;">
                            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem;">
                                <i data-lucide="alert-circle" style="width:20px;height:20px;color:var(--warning);"></i>
                                <h5 style="margin: 0;">Risk & Compliance</h5>
                            </div>
                            <div style="font-size: 0.875rem; line-height: 1.6; color: var(--text-secondary);">
                                <div style="margin-bottom: 0.5rem;">• <strong>Data sovereignty:</strong> All systems GDPR compliant</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Access controls:</strong> SSO enabled across 95% of tools</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Audit trail:</strong> 100% activity logging enabled</div>
                                <div>• <strong>Vendor SLAs:</strong> All critical systems have 99.9% uptime guarantees</div>
                            </div>
                        </div>
                        
                        <div class="stat-card" style="padding: 1.5rem;">
                            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem;">
                                <i data-lucide="target" style="width:20px;height:20px;color:var(--accent);"></i>
                                <h5 style="margin: 0;">Strategic Recommendations</h5>
                            </div>
                            <div style="font-size: 0.875rem; line-height: 1.6; color: var(--text-secondary);">
                                <div style="margin-bottom: 0.5rem;">• <strong>AI Integration:</strong> Pilot GitHub Copilot for 20% productivity gain</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Automation:</strong> Expand Zapier usage to save 15h/week</div>
                                <div style="margin-bottom: 0.5rem;">• <strong>Consolidation:</strong> Migrate from 3 PM tools to 1 (save $24K/year)</div>
                                <div>• <strong>Training:</strong> Invest in advanced Figma training (ROI: 3.5x)</div>
                            </div>
                        </div>
                    </div>
                </div>
            `;
            
            // Render system usage bars with business metrics
            const systemBarsContainer = document.getElementById('systemBars');
            const systemMetrics = [
                { system: 'GitHub', usage: 92, revenue_impact: '$125K', efficiency: '+35%', color: '#6366f1' },
                { system: 'Slack', usage: 88, revenue_impact: '$89K', efficiency: '+28%', color: '#8b5cf6' },
                { system: 'Figma', usage: 76, revenue_impact: '$67K', efficiency: '+42%', color: '#ec4899' },
                { system: 'Jira', usage: 71, revenue_impact: '$54K', efficiency: '+22%', color: '#f59e0b' },
                { system: 'VS Code', usage: 85, revenue_impact: '$98K', efficiency: '+31%', color: '#10b981' },
                { system: 'Google Workspace', usage: 94, revenue_impact: '$112K', efficiency: '+18%', color: '#3b82f6' },
                { system: 'Notion', usage: 63, revenue_impact: '$38K', efficiency: '+25%', color: '#14b8a6' },
                { system: 'Linear', usage: 58, revenue_impact: '$32K', efficiency: '+19%', color: '#f97316' }
            ];
            
            systemMetrics.forEach(metric => {
                const div = document.createElement('div');
                div.className = 'system-bar';
                div.style.cssText = 'margin-bottom: 1.5rem; padding: 1rem; background: var(--card-bg); border-radius: 8px; border: 1px solid var(--card-border);';
                
                div.innerHTML = `
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
                        <div style="display: flex; align-items: center; gap: 0.75rem;">
                            <div style="width: 8px; height: 8px; border-radius: 50%; background: ${metric.color};"></div>
                            <div class="system-name" style="font-weight: 600; font-size: 1rem;">${metric.system}</div>
                        </div>
                        <div style="display: flex; gap: 2rem; font-size: 0.875rem;">
                            <div><span style="color: var(--text-secondary);">Revenue Impact:</span> <strong style="color: var(--success);">${metric.revenue_impact}</strong></div>
                            <div><span style="color: var(--text-secondary);">Efficiency Gain:</span> <strong style="color: var(--primary);">${metric.efficiency}</strong></div>
                            <div><span style="color: var(--text-secondary);">Adoption:</span> <strong>${metric.usage}%</strong></div>
                        </div>
                    </div>
                    <div class="system-progress" style="background: var(--lighter-gray); height: 12px; border-radius: 6px; overflow: hidden;">
                        <div class="system-fill" style="width: ${metric.usage}%; height: 100%; background: ${metric.color}; transition: width 0.5s ease; display: flex; align-items: center; justify-content: flex-end; padding-right: 0.5rem; color: white; font-size: 0.75rem; font-weight: 600;">
                            ${metric.usage}%
                        </div>
                    </div>
                `;
                
                systemBarsContainer.appendChild(div);
            });
            
        } else {
            container.innerHTML = '<p>Error loading systems data</p>';
        }
        
        refreshIcons();
    } catch (error) {
        console.error('Error loading systems:', error);
        container.innerHTML = '<p>Error loading systems. Please run the pipeline first.</p>';
    }
}

// Connection management functions
function connectSystem(systemName) {
    const tokenInput = document.getElementById(`${systemName}Token`);
    const token = tokenInput ? tokenInput.value : '';
    
    if (!token || token.trim() === '') {
        alert('Please enter an API token/key');
        return;
    }
    
    // Simulate connection (in a real app, this would call the backend)
    showNotification(`Enabling simulated connection for ${systemName}...`);
    
    setTimeout(() => {
        showNotification(`✓ Simulated connection enabled for ${systemName.charAt(0).toUpperCase() + systemName.slice(1)}`);
        
        // Update UI to show connected state
        const card = tokenInput.closest('.connection-card');
        const statusBadge = card.querySelector('.connection-status');
        statusBadge.className = 'connection-status connected';
        statusBadge.title = 'Simulated demo connection (no live API ingestion)';
        statusBadge.innerHTML = '<i data-lucide="beaker" style="width:16px;height:16px;"></i> Simulated';
        
        // Update input and button
        tokenInput.value = '••••••••••••••••';
        tokenInput.disabled = true;
        
        const button = card.querySelector('.btn-primary');
        button.className = 'btn btn-secondary btn-sm';
        button.textContent = 'Disconnect';
        button.onclick = () => disconnectSystem(systemName);
        
        refreshIcons();
    }, 1500);
}

function disconnectSystem(systemName) {
    if (!confirm(`Are you sure you want to disconnect ${systemName}?`)) {
        return;
    }
    
    showNotification(`Disconnecting from ${systemName}...`);
    
    setTimeout(() => {
        showNotification(`Disconnected from ${systemName.charAt(0).toUpperCase() + systemName.slice(1)}`);
        
        // Update UI to show disconnected state
        const tokenInput = document.getElementById(`${systemName}Token`);
        const card = tokenInput.closest('.connection-card');
        const statusBadge = card.querySelector('.connection-status');
        statusBadge.className = 'connection-status disconnected';
        statusBadge.innerHTML = '<i data-lucide="circle" style="width:16px;height:16px;"></i> Not Connected';
        
        // Update input and button
        tokenInput.value = '';
        tokenInput.disabled = false;
        
        const button = card.querySelector('.btn-secondary');
        button.className = 'btn btn-primary btn-sm';
        button.textContent = 'Connect';
        button.onclick = () => connectSystem(systemName);
        
        refreshIcons();
    }, 1000);
}

// Render Enhanced Timeline Visualization
async function renderTimelineVisualization(personId, date) {
    const container = document.getElementById('timelineVisualization');
    if (!container) return;
    
    try {
        // Create enhanced timeline instance with extended hours
        const timeline = new EnhancedTimelineVisualization('timelineVisualization', {
            startHour: 8,
            endHour: 20
        });
        
        // Load and render data with date parameter
        const dateObj = date ? new Date(date + 'T00:00:00') : new Date('2025-01-06T00:00:00');
        await timeline.loadData(personId, dateObj);
        timeline.render();
    } catch (error) {
        console.error('Error rendering timeline visualization:', error);
        container.innerHTML = '<p style="color: var(--danger); padding: 1rem;">Error loading timeline visualization. Please try again.</p>';
    }
}

function showNotification(message) {
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #2563eb;
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        z-index: 10000;
        animation: slideIn 0.3s ease;
    `;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

window.openAnnotateUnobservedModal = function(blockIndex, block) {
    const modal = document.createElement('div');
    modal.id = 'annotateUnobservedModal';
    modal.style.cssText = 'position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; z-index: 1000;';

    const activityOptions = [
        { value: 'offline_meeting', label: 'Offline Meeting' },
        { value: 'lunch_break', label: 'Lunch / Break' },
        { value: 'focus_time', label: 'Focus Time (no digital)' },
        { value: 'commute', label: 'Commute' },
        { value: 'personal', label: 'Personal Time' },
        { value: 'client_call', label: 'Client Call (phone)' },
        { value: 'other', label: 'Other' }
    ];
    const optionsHtml = activityOptions.map(o => `<option value="${o.value}">${o.label}</option>`).join('');

    modal.innerHTML = `
        <div style="background: var(--white); border-radius: 12px; padding: 2rem; max-width: 500px; width: 90%; box-shadow: var(--shadow-executive);">
            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1.5rem;">
                <i data-lucide="edit-3" style="width:24px;height:24px;color:var(--primary);"></i>
                <h3 style="margin: 0;">Annotate Unobserved Time</h3>
            </div>
            <div style="background: var(--lighter-gray); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; font-size: 0.875rem;">
                <strong>Time:</strong> ${block.start || block.start_time} – ${block.end || block.end_time} (${(block.duration || block.duration_minutes || 0).toFixed(0)} min)
            </div>
            <div style="margin-bottom: 1rem;">
                <label style="display: block; font-weight: 500; margin-bottom: 0.5rem;">What were you doing?</label>
                <select id="annotateActivityType" style="width: 100%; padding: 0.75rem; border: 1px solid var(--card-border); border-radius: 6px; font-size: 0.875rem;">
                    ${optionsHtml}
                </select>
            </div>
            <div style="margin-bottom: 1rem;">
                <label style="display: block; font-weight: 500; margin-bottom: 0.5rem;">Project (optional)</label>
                <input type="text" id="annotateProject" placeholder="e.g. acme_website" style="width: 100%; padding: 0.75rem; border: 1px solid var(--card-border); border-radius: 6px; font-size: 0.875rem;">
            </div>
            <div style="margin-bottom: 1.5rem;">
                <label style="display: block; font-weight: 500; margin-bottom: 0.5rem;">Notes (optional)</label>
                <textarea id="annotateNotes" placeholder="Any additional context..." style="width: 100%; padding: 0.75rem; border: 1px solid var(--card-border); border-radius: 6px; font-size: 0.875rem; min-height: 80px; font-family: var(--font-sans);"></textarea>
            </div>
            <div style="display: flex; gap: 0.75rem; justify-content: flex-end;">
                <button onclick="document.getElementById('annotateUnobservedModal').remove()" style="padding: 0.625rem 1.25rem; border: 1px solid var(--card-border); border-radius: 8px; background: var(--card-bg); cursor: pointer; font-size: 0.875rem;">Cancel</button>
                <button onclick="window.submitUnobservedAnnotation(${blockIndex})" style="padding: 0.625rem 1.25rem; border: none; border-radius: 8px; background: var(--primary); color: white; cursor: pointer; font-size: 0.875rem; font-weight: 500;">Save Annotation</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    refreshIcons();
};

window.submitUnobservedAnnotation = function(blockIndex) {
    const activityType = document.getElementById('annotateActivityType').value;
    const project = document.getElementById('annotateProject').value.trim();
    const notes = document.getElementById('annotateNotes').value.trim();

    const annotation = {
        block_index: blockIndex,
        activity_type: activityType,
        project: project || null,
        notes: notes || null,
        annotated_at: new Date().toISOString()
    };

    if (!window.unobservedAnnotations) window.unobservedAnnotations = {};
    const key = `${window.currentPersonaId}_${currentDate}_${blockIndex}`;
    window.unobservedAnnotations[key] = annotation;

    fetch('/api/audit/event', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: 'unobserved_annotation', ...annotation, persona_id: window.currentPersonaId, date: currentDate })
    }).catch(() => {});

    document.getElementById('annotateUnobservedModal').remove();
    showNotification('Annotation saved (demo only – not persisted to backend)');

    if (window.currentPersonaId) {
        loadPersonaDetails(window.currentPersonaId, currentDate);
    }
};
