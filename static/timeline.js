// Timeline Visualization Component

class TimelineVisualization {
    constructor(containerId, options = {}) {
        this.container = document.getElementById(containerId);
        this.options = {
            startHour: options.startHour || 8,
            endHour: options.endHour || 18,
            ...options
        };
        
        this.data = null;
        this.tooltip = null;
        this.expansionPanel = null;
        this.currentView = 'day';
    }
    
    async loadData(personId, date = null) {
        try {
            const url = date 
                ? `/api/timeline/${personId}?date=${date}`
                : `/api/timeline/${personId}`;
            
            const response = await fetch(url);
            this.data = await response.json();
            
            if (this.data.status === 'success') {
                return this.data;
            } else {
                throw new Error(this.data.message || 'Failed to load timeline data');
            }
        } catch (error) {
            console.error('Error loading timeline data:', error);
            throw error;
        }
    }
    
    render() {
        if (!this.data || this.data.status !== 'success') {
            this.container.innerHTML = '<p>No timeline data available</p>';
            return;
        }
        
        this.container.innerHTML = '';
        
        // Create main structure
        const wrapper = document.createElement('div');
        wrapper.className = 'timeline-visualization';
        
        // Header
        const header = document.createElement('h4');
        header.innerHTML = '<i data-lucide="calendar-clock" style="width:20px;height:20px;"></i> Interactive Timeline';
        wrapper.appendChild(header);
        
        // Controls
        const controls = this.createControls();
        wrapper.appendChild(controls);
        
        // Canvas
        const canvas = this.createCanvas();
        wrapper.appendChild(canvas);
        
        // Legend
        const legend = this.createLegend();
        wrapper.appendChild(legend);
        
        // Tooltip (hidden by default)
        this.tooltip = this.createTooltip();
        document.body.appendChild(this.tooltip);
        
        this.container.appendChild(wrapper);
        
        // Render timeline bands
        this.renderBands();
        
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
    }
    
    createControls() {
        const controls = document.createElement('div');
        controls.className = 'timeline-controls';
        
        // View selector
        const viewSelector = document.createElement('div');
        viewSelector.className = 'timeline-view-selector';
        
        const dayBtn = document.createElement('button');
        dayBtn.className = 'timeline-view-btn active';
        dayBtn.textContent = 'Day';
        dayBtn.onclick = () => this.switchView('day');
        
        viewSelector.appendChild(dayBtn);
        controls.appendChild(viewSelector);
        
        // Filters
        const filters = document.createElement('div');
        filters.className = 'timeline-filters';
        
        const filterBtn = document.createElement('button');
        filterBtn.className = 'timeline-filter-btn';
        filterBtn.innerHTML = '<i data-lucide="filter" style="width:14px;height:14px;"></i> Filters';
        filterBtn.onclick = () => this.showFilters();
        
        filters.appendChild(filterBtn);
        controls.appendChild(filters);
        
        return controls;
    }
    
    createCanvas() {
        const canvas = document.createElement('div');
        canvas.className = 'timeline-canvas';
        
        // Time axis
        const axis = document.createElement('div');
        axis.className = 'timeline-axis';
        
        for (let hour = this.options.startHour; hour <= this.options.endHour; hour++) {
            const mark = document.createElement('div');
            mark.className = 'timeline-hour-mark';
            mark.textContent = `${hour}:00`;
            axis.appendChild(mark);
        }
        
        canvas.appendChild(axis);
        
        // Timeline track
        const track = document.createElement('div');
        track.className = 'timeline-track';
        track.id = 'timeline-track';
        
        canvas.appendChild(track);
        
        return canvas;
    }
    
    createLegend() {
        const legend = document.createElement('div');
        legend.className = 'timeline-legend';
        
        const items = [
            { type: 'billable-client', label: 'Billable Client' },
            { type: 'non-billable-client', label: 'Non-Billable Client' },
            { type: 'internal-operations', label: 'Internal Operations' },
            { type: 'rework', label: 'Rework' },
            { type: 'coordination-overhead', label: 'Coordination' },
            { type: 'deep-work', label: 'Deep-work signature' },
            { type: 'fragmented', label: 'Fragmentation signature' },
            { type: 'unobserved', label: 'Unknown state (unobserved)' }
        ];
        
        items.forEach(item => {
            const legendItem = document.createElement('div');
            legendItem.className = 'timeline-legend-item';
            
            const color = document.createElement('div');
            color.className = `timeline-legend-color ${item.type}`;
            
            const label = document.createElement('span');
            label.textContent = item.label;
            
            legendItem.appendChild(color);
            legendItem.appendChild(label);
            legend.appendChild(legendItem);
        });
        
        return legend;
    }
    
    createTooltip() {
        const tooltip = document.createElement('div');
        tooltip.className = 'timeline-tooltip';
        tooltip.id = 'timeline-tooltip';
        return tooltip;
    }
    
    renderBands() {
        const track = document.getElementById('timeline-track');
        if (!track) return;
        
        const workblocks = this.data.timeline.workblocks;
        const totalMinutes = (this.options.endHour - this.options.startHour) * 60;
        
        workblocks.forEach((block, index) => {
            const band = this.createBand(block, index, totalMinutes);
            track.appendChild(band);
        });
    }
    
    createBand(block, index, totalMinutes) {
        const band = document.createElement('div');
        band.className = 'timeline-band';
        
        // Add work type class
        const workTypeClass = block.work_type.replace(/_/g, '-');
        band.classList.add(workTypeClass);
        
        // Add quality classes
        if (block.is_deep_work) {
            band.classList.add('deep-work');
        }
        if (block.is_fragmented) {
            band.classList.add('fragmented');
        }
        
        // Add confidence class
        const confidenceClass = this.getConfidenceClass(block.confidence);
        band.classList.add(`confidence-${confidenceClass}`);
        
        // Calculate position and width
        const startMinutes = this.timeToMinutes(block.start_time);
        const endMinutes = this.timeToMinutes(block.end_time);
        const duration = endMinutes - startMinutes;
        
        const left = ((startMinutes - (this.options.startHour * 60)) / totalMinutes) * 100;
        const width = (duration / totalMinutes) * 100;
        
        band.style.left = `${left}%`;
        band.style.width = `${width}%`;
        
        // Content
        const content = document.createElement('div');
        content.className = 'timeline-band-content';
        
        const title = document.createElement('div');
        title.className = 'timeline-band-title';
        title.textContent = block.project_name || 'Unknown Project';
        
        const subtitle = document.createElement('div');
        subtitle.className = 'timeline-band-subtitle';
        subtitle.textContent = `${block.duration_minutes.toFixed(2)} min`;
        
        content.appendChild(title);
        content.appendChild(subtitle);
        band.appendChild(content);
        
        // Event listeners
        band.addEventListener('mouseenter', (e) => this.showTooltip(e, block));
        band.addEventListener('mouseleave', () => this.hideTooltip());
        band.addEventListener('click', () => this.expandBlock(block, index));
        
        return band;
    }
    
    timeToMinutes(timeStr) {
        const [hours, minutes] = timeStr.split(':').map(Number);
        return hours * 60 + minutes;
    }
    
    getConfidenceClass(confidence) {
        if (confidence >= 0.7) return 'high';
        if (confidence >= 0.4) return 'medium';
        return 'low';
    }
    
    showTooltip(event, block) {
        const tooltip = this.tooltip;
        if (!tooltip) return;
        
        const confidenceClass = this.getConfidenceClass(block.confidence);
        const confidencePercent = Math.round(block.confidence * 100);
        
        const isUnobserved = block.block_kind === 'unobserved' || block.work_type === 'unobserved';
        const showEcon = !!window.showDemoEconomics;
        const revenueLine = isUnobserved
            ? ''
            : (showEcon ? `<div class="timeline-tooltip-detail">💰 Revenue (Est.): $${block.revenue.toFixed(2)}</div>` : '');

        tooltip.innerHTML = `
            <div class="timeline-tooltip-header">
                <div class="timeline-tooltip-title">${block.project_name}</div>
                <span class="timeline-tooltip-confidence ${confidenceClass}">${confidencePercent}%</span>
            </div>
            <div class="timeline-tooltip-time">
                ${block.start_time} - ${block.end_time} (${block.duration_minutes.toFixed(2)} minutes)
            </div>
            <div class="timeline-tooltip-details">
                <div class="timeline-tooltip-detail">
                    💼 Work Type: ${this.formatWorkType(block.work_type)}
                </div>
                <div class="timeline-tooltip-detail">
                    ${isUnobserved ? '❓ Unknown state (no signals)' : (block.is_deep_work ? '🔥 Deep-work signature' : '⚡ Normal work')}
                </div>
                <div class="timeline-tooltip-detail">
                    🔄 Context Switches: ${block.context_switches}
                </div>
                ${revenueLine}
            </div>
            <div class="timeline-tooltip-systems">
                Systems: ${block.systems_used.join(', ')}
            </div>
            <div class="timeline-tooltip-footer">
                Click to expand details →
            </div>
        `;
        
        // Position tooltip
        const rect = event.target.getBoundingClientRect();
        tooltip.style.left = `${rect.left + rect.width / 2}px`;
        tooltip.style.top = `${rect.top - 10}px`;
        tooltip.style.transform = 'translate(-50%, -100%)';
        tooltip.classList.add('visible');
    }
    
    hideTooltip() {
        if (this.tooltip) {
            this.tooltip.classList.remove('visible');
        }
    }
    
    expandBlock(block, index) {
        // Remove existing expansion panel
        if (this.expansionPanel) {
            this.expansionPanel.remove();
        }
        
        // Create expansion panel
        const panel = document.createElement('div');
        panel.className = 'timeline-expansion-panel';

        const showEcon = !!window.showDemoEconomics;
        const isUnobserved = block.block_kind === 'unobserved' || block.work_type === 'unobserved';
        const financialHtml = (!showEcon || isUnobserved) ? '' : `
                <div class="timeline-expansion-section">
                    <h5><i data-lucide="dollar-sign" style="width:16px;height:16px;"></i> Financial Impact (Est.)</h5>
                    <div class="timeline-expansion-grid">
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Revenue:</span>
                            <span class="timeline-expansion-value" style="color: var(--success);">$${block.revenue.toFixed(2)}</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Cost:</span>
                            <span class="timeline-expansion-value">$${block.cost.toFixed(2)}</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Margin:</span>
                            <span class="timeline-expansion-value" style="color: var(--success);">$${block.margin.toFixed(2)}</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Billable:</span>
                            <span class="timeline-expansion-value">${block.billable_minutes} min</span>
                        </div>
                    </div>
                </div>
        `;

        const breakdown = block.confidence_breakdown && Array.isArray(block.confidence_breakdown.components)
            ? block.confidence_breakdown.components
            : [];
        const breakdownHtml = breakdown.length === 0 ? '' : `
                <div class="timeline-expansion-section">
                    <h5><i data-lucide="shield" style="width:16px;height:16px;"></i> Confidence Breakdown</h5>
                    ${breakdown.map(c => {
                        const pct = Math.round((c.score || 0) * 100);
                        const w = Math.round((c.weight || 0) * 100);
                        return `<div style="padding: 0.25rem 0;"><strong>${c.label || c.key}:</strong> ${pct}% (weight ${w}%)</div>`;
                    }).join('')}
                </div>
        `;
        
        panel.innerHTML = `
            <div class="timeline-expansion-header">
                <div class="timeline-expansion-title">${block.project_name} - ${block.start_time} to ${block.end_time}</div>
                <button class="timeline-expansion-close">×</button>
            </div>
            
            <div class="timeline-expansion-content">
                <div class="timeline-expansion-section">
                    <h5><i data-lucide="info" style="width:16px;height:16px;"></i> WorkBlock Summary</h5>
                    <div class="timeline-expansion-grid">
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Project:</span>
                            <span class="timeline-expansion-value">${block.project_id}</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Client:</span>
                            <span class="timeline-expansion-value">${block.client_name}</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Work Type:</span>
                            <span class="timeline-expansion-value">${this.formatWorkType(block.work_type)}</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Confidence:</span>
                            <span class="timeline-expansion-value">${Math.round(block.confidence * 100)}%</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Deep Work:</span>
                            <span class="timeline-expansion-value">${block.is_deep_work ? 'Yes' : 'No'}</span>
                        </div>
                        <div class="timeline-expansion-item">
                            <span class="timeline-expansion-label">Context Switches:</span>
                            <span class="timeline-expansion-value">${block.context_switches}</span>
                        </div>
                    </div>
                </div>
                
                ${block.inference_reasoning && block.inference_reasoning.length > 0 ? `
                <div class="timeline-expansion-section">
                    <h5><i data-lucide="lightbulb" style="width:16px;height:16px;"></i> Inference Reasoning</h5>
                    ${block.inference_reasoning.map(reason => `<div style="padding: 0.25rem 0;">✓ ${reason}</div>`).join('')}
                </div>
                ` : ''}

                ${breakdownHtml}
                
                ${financialHtml}
                
                ${block.events && block.events.length > 0 ? `
                <div class="timeline-expansion-section">
                    <h5><i data-lucide="list" style="width:16px;height:16px;"></i> Event Timeline (${block.event_count} events, showing first 10)</h5>
                    <div class="timeline-event-list">
                        ${block.events.map(event => `
                            <div class="timeline-event-item">
                                <div class="timeline-event-time">${event.timestamp}</div>
                                <i data-lucide="${this.getSystemIcon(event.system)}" class="timeline-event-icon"></i>
                                <div class="timeline-event-details">
                                    <strong>${event.system}</strong> - ${event.activity_type}
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
                ` : ''}
                
                <div class="timeline-quick-actions">
                    <button class="timeline-action-btn" onclick="openEditModal(${index}, ${JSON.stringify(block).replace(/"/g, '&quot;')})">
                        <i data-lucide="edit-3" style="width:14px;height:14px;"></i> Edit WorkBlock
                    </button>
                    <button class="timeline-action-btn" onclick="alert('View full project details')">
                        <i data-lucide="folder" style="width:14px;height:14px;"></i> View Project
                    </button>
                    <button class="timeline-action-btn" onclick="alert('See team collaboration')">
                        <i data-lucide="users" style="width:14px;height:14px;"></i> Team Work
                    </button>
                </div>
            </div>
        `;
        
        // Add close handler
        const closeBtn = panel.querySelector('.timeline-expansion-close');
        closeBtn.onclick = () => panel.remove();
        
        // Insert after canvas
        const canvas = this.container.querySelector('.timeline-canvas');
        canvas.after(panel);
        
        this.expansionPanel = panel;
        
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
        
        // Scroll to panel
        panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
    
    formatWorkType(workType) {
        return workType.split('_').map(word => 
            word.charAt(0).toUpperCase() + word.slice(1)
        ).join(' ');
    }
    
    getSystemIcon(system) {
        const icons = {
            'github': 'github',
            'gitlab': 'gitlab',
            'slack': 'message-square',
            'figma': 'figma',
            'clickup': 'check-square',
            'google_docs': 'file-text',
            'notion': 'file',
            'google_calendar': 'calendar',
            'hubspot': 'users',
            'xero': 'dollar-sign',
            'excel': 'table'
        };
        return icons[system] || 'circle';
    }
    
    switchView(view) {
        this.currentView = view;
        // Update active button
        const buttons = this.container.querySelectorAll('.timeline-view-btn');
        buttons.forEach(btn => {
            btn.classList.toggle('active', btn.textContent.toLowerCase() === view);
        });
    }
    
    showFilters() {
        alert('Filter functionality coming soon!');
    }
}

// Export for use in other scripts
window.TimelineVisualization = TimelineVisualization;
