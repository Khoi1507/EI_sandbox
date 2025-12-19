// WorkBlock Editing Functionality

let currentEditingBlock = null;
let blockEdits = {};
let blockComments = {};

function getBlockKey(blockIndex, blockData) {
    const blockId = blockData && blockData.id ? String(blockData.id) : null;
    if (blockId) return `block_${blockId}`;
    return `block_${blockIndex}`;
}

// Load edits from localStorage
function loadEdits() {
    const saved = localStorage.getItem('ei_block_edits');
    if (saved) {
        blockEdits = JSON.parse(saved);
    }
    
    const savedComments = localStorage.getItem('ei_block_comments');
    if (savedComments) {
        blockComments = JSON.parse(savedComments);
    }
}

// Save edits to localStorage
function saveEdits() {
    localStorage.setItem('ei_block_edits', JSON.stringify(blockEdits));
    localStorage.setItem('ei_block_comments', JSON.stringify(blockComments));
}

// Fetch all projects and clients from backend (three-tier loading)
async function getProjectsAndClients() {
    try {
        const response = await fetch('/api/config/projects-clients');
        if (response.ok) {
            const data = await response.json();
            if (data.status === 'success') {
                return {
                    projects: data.projects || [],
                    clients: data.clients || []
                };
            }
        }
    } catch (error) {
        console.warn('Could not fetch projects/clients from API, using fallback:', error);
    }
    
    // Fallback: extract from current timeline
    const projects = new Set();
    const clients = new Set();
    
    if (window.currentTimeline) {
        window.currentTimeline.forEach(block => {
            if (block.project_id && block.project_id !== 'unknown') projects.add(block.project_id);
            if (block.client_id && block.client_id !== 'unknown') clients.add(block.client_id);
        });
    }
    
    return {
        projects: Array.from(projects).map(id => ({id, name: id.replace('_', ' ').title(), client_id: 'unknown'})).sort((a,b) => a.name.localeCompare(b.name)),
        clients: Array.from(clients).map(id => ({id, name: id.replace('_', ' ').title()})).sort((a,b) => a.name.localeCompare(b.name))
    };
}

// Open edit modal (non-blocking)
function openEditModal(blockIdOrIndex, blockData, blockIndex = null) {
    const numericIndex = Number.isFinite(Number(blockIdOrIndex)) ? Number(blockIdOrIndex) : blockIndex;
    currentEditingBlock = { index: numericIndex, id: blockData?.id ? String(blockData.id) : null, data: blockData };
    
    // Show modal immediately
    document.getElementById('editModal').style.display = 'flex';
    
    // Populate block info
    const blockInfo = document.getElementById('editBlockInfo');

    const isUnobserved = blockData && (blockData.block_kind === 'unobserved' || blockData.work_type === 'unobserved');
    const title = isUnobserved ? 'Unobserved Block' : `Block ${(numericIndex ?? 0) + 1}`;
    blockInfo.innerHTML = `
        <p><strong>${title}:</strong> ${blockData.start} - ${blockData.end} (${blockData.duration.toFixed(2)} min)</p>
        ${isUnobserved ? '<p><strong>Signal:</strong> No observed digital activity</p>' : `<p><strong>Primary Activity:</strong> ${blockData.primary_system} / ${blockData.primary_activity}</p>`}
        ${isUnobserved ? '' : `<p><strong>Events:</strong> ${blockData.event_count} | <strong>Confidence:</strong> ${(blockData.confidence * 100).toFixed(0)}%</p>`}
    `;
    
    // Get existing edit or use current data
    const blockKey = getBlockKey(numericIndex, blockData);
    const existingEdit = blockEdits[blockKey] || {};
    
    // Set work type immediately
    const workTypeSelect = document.getElementById('editWorkType');
    workTypeSelect.value = existingEdit.work_type || (isUnobserved ? 'non_work' : (blockData.work_type || 'billable_client'));
    
    // Set billable percentage immediately
    const defaultBillablePct = isUnobserved ? 0 : 100;
    const billablePct = existingEdit.billable_pct !== undefined ? existingEdit.billable_pct : defaultBillablePct;
    document.getElementById('editBillable').value = billablePct;
    updateBillableButtons(billablePct);
    
    // Set notes immediately
    document.getElementById('editNotes').value = existingEdit.notes || '';
    
    // Load comments immediately
    loadComments(blockKey);
    
    // Load dropdowns asynchronously
    loadEditModalDropdowns(blockData, existingEdit);
}

// Load dropdown data asynchronously
async function loadEditModalDropdowns(blockData, existingEdit) {
    const projectSelect = document.getElementById('editProject');
    const clientSelect = document.getElementById('editClient');
    
    // Show loading state
    projectSelect.innerHTML = '<option value="">Loading projects...</option>';
    clientSelect.innerHTML = '<option value="">Loading clients...</option>';
    projectSelect.disabled = true;
    clientSelect.disabled = true;
    
    try {
        // Fetch data from API
        const { projects, clients } = await getProjectsAndClients();
        
        // Populate project dropdown
        projectSelect.innerHTML = '<option value="">Select project...</option>';
        projects.forEach(project => {
            const option = document.createElement('option');
            option.value = project.id;
            option.textContent = project.name;
            if (project.id === (existingEdit.project || blockData.project_id)) {
                option.selected = true;
            }
            projectSelect.appendChild(option);
        });
        
        // Add "Add New" option
        const newProjectOption = document.createElement('option');
        newProjectOption.value = '__new__';
        newProjectOption.textContent = '➕ Add New Project...';
        newProjectOption.style.fontWeight = 'bold';
        newProjectOption.style.color = '#2563eb';
        projectSelect.appendChild(newProjectOption);
        
        // Populate client dropdown
        clientSelect.innerHTML = '<option value="">Select client...</option>';
        clients.forEach(client => {
            const option = document.createElement('option');
            option.value = client.id;
            option.textContent = client.name;
            if (client.id === (existingEdit.client || blockData.client_id)) {
                option.selected = true;
            }
            clientSelect.appendChild(option);
        });
        
        // Add "Add New" option
        const newClientOption = document.createElement('option');
        newClientOption.value = '__new__';
        newClientOption.textContent = '➕ Add New Client...';
        newClientOption.style.fontWeight = 'bold';
        newClientOption.style.color = '#2563eb';
        clientSelect.appendChild(newClientOption);
        
        // Enable dropdowns
        projectSelect.disabled = false;
        clientSelect.disabled = false;
        
    } catch (error) {
        console.error('Error loading dropdowns:', error);
        projectSelect.innerHTML = '<option value="">Error loading projects</option>';
        clientSelect.innerHTML = '<option value="">Error loading clients</option>';
    }
}

// Close edit modal
function closeEditModal() {
    document.getElementById('editModal').style.display = 'none';
    currentEditingBlock = null;
}

// Update billable buttons
function updateBillableButtons(value) {
    document.querySelectorAll('.billable-btn').forEach(btn => {
        btn.classList.remove('active');
        if (parseInt(btn.dataset.value) === parseInt(value)) {
            btn.classList.add('active');
        }
    });
}

// Calculate percentage from hours
function setBillableByHours(hours) {
    if (!currentEditingBlock) return;
    const blockDuration = currentEditingBlock.data.duration || 480; // Default 8 hours in minutes
    const percentage = Math.round((hours * 60 / blockDuration) * 100);
    const clampedPct = Math.max(0, Math.min(100, percentage));
    document.getElementById('editBillable').value = clampedPct;
    updateBillableButtons(clampedPct);
}

// Debounce function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Setup all event handlers
document.addEventListener('DOMContentLoaded', () => {
    // Billable percentage button handlers
    document.querySelectorAll('.billable-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const value = btn.dataset.value;
            document.getElementById('editBillable').value = value;
            updateBillableButtons(value);
        });
    });
    
    // Hour shortcut button handlers
    document.querySelectorAll('.shortcut-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const hours = parseInt(btn.dataset.hours);
            setBillableByHours(hours);
        });
    });
    
    // Custom input handler with validation and debouncing
    const billableInput = document.getElementById('editBillable');
    if (billableInput) {
        billableInput.addEventListener('input', debounce((e) => {
            let value = parseInt(e.target.value);
            
            // Validate and clamp
            if (isNaN(value)) {
                value = 0;
            }
            value = Math.max(0, Math.min(100, value));
            
            // Update input if clamped
            if (e.target.value !== value.toString()) {
                e.target.value = value;
            }
            
            // Visual feedback
            if (value >= 0 && value <= 100) {
                e.target.style.borderColor = '#d1d5db';
                e.target.style.backgroundColor = '#ffffff';
            }
            
            updateBillableButtons(value);
        }, 300));
        
        // Immediate validation on blur
        billableInput.addEventListener('blur', (e) => {
            let value = parseInt(e.target.value) || 0;
            value = Math.max(0, Math.min(100, value));
            e.target.value = value;
            updateBillableButtons(value);
        });
    }
    
    // Handle "Add New" project/client selection
    const projectSelect = document.getElementById('editProject');
    if (projectSelect) {
        projectSelect.addEventListener('change', (e) => {
            if (e.target.value === '__new__') {
                const newProject = prompt('Enter new project ID (e.g., client_x_newproject):');
                if (newProject && newProject.trim()) {
                    const option = document.createElement('option');
                    option.value = newProject.trim();
                    option.textContent = newProject.trim().replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
                    option.selected = true;
                    projectSelect.insertBefore(option, projectSelect.lastElementChild);
                } else {
                    e.target.value = '';
                }
            }
        });
    }
    
    const clientSelect = document.getElementById('editClient');
    if (clientSelect) {
        clientSelect.addEventListener('change', (e) => {
            if (e.target.value === '__new__') {
                const newClient = prompt('Enter new client ID (e.g., client_z):');
                if (newClient && newClient.trim()) {
                    const option = document.createElement('option');
                    option.value = newClient.trim();
                    option.textContent = newClient.trim().replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
                    option.selected = true;
                    clientSelect.insertBefore(option, clientSelect.lastElementChild);
                } else {
                    e.target.value = '';
                }
            }
        });
    }
});

// Load comments for a block
function loadComments(blockKey) {
    const comments = blockComments[blockKey] || [];
    const container = document.getElementById('editComments');
    
    if (comments.length === 0) {
        container.innerHTML = '<p style="color: #6b7280; font-size: 0.9rem;">No comments yet</p>';
        return;
    }
    
    container.innerHTML = comments.map(comment => `
        <div class="comment-item">
            <div class="comment-header">
                <div>
                    <span class="comment-author">${comment.author}</span>
                    <span class="comment-role">${comment.role}</span>
                </div>
                <span class="comment-time">${comment.time}</span>
            </div>
            <div class="comment-text">${comment.text}</div>
        </div>
    `).join('');
}

// Add comment
function addComment() {
    if (!currentEditingBlock) return;
    
    const commentText = document.getElementById('newComment').value.trim();
    if (!commentText) return;

    const blockKey = getBlockKey(currentEditingBlock.index, currentEditingBlock.data);
    
    if (!blockComments[blockKey]) {
        blockComments[blockKey] = [];
    }
    
    const comment = {
        author: 'Marcus Rodriguez', // Demo: hardcoded user
        role: 'Employee',
        time: new Date().toLocaleString(),
        text: commentText
    };
    
    blockComments[blockKey].push(comment);
    saveEdits();
    
    // Clear input and reload comments
    document.getElementById('newComment').value = '';
    loadComments(blockKey);
}

// Save edit
function saveEdit() {
    if (!currentEditingBlock) return;
    
    const blockKey = getBlockKey(currentEditingBlock.index, currentEditingBlock.data);
    
    // Get form values
    const edit = {
        project: document.getElementById('editProject').value,
        client: document.getElementById('editClient').value,
        work_type: document.getElementById('editWorkType').value,
        billable_pct: parseInt(document.getElementById('editBillable').value),
        notes: document.getElementById('editNotes').value.trim(),
        status: 'pending', // Pending manager review
        edited_at: new Date().toISOString(),
        edited_by: 'Marcus Rodriguez' // Demo: hardcoded user
    };
    
    // Validate
    const needsProjectClient = edit.work_type && String(edit.work_type).includes('billable');
    if (needsProjectClient && (!edit.project || !edit.client)) {
        alert('Please select both project and client for billable work');
        return;
    }

    if (!edit.project) edit.project = 'unknown';
    if (!edit.client) edit.client = 'unknown';
    
    // Save edit
    blockEdits[blockKey] = edit;
    saveEdits();
    
    // Close modal
    closeEditModal();
    
    // Refresh timeline to show edited status
    if (window.currentTimeline) {
        renderTimeline(window.currentTimeline);
    }
    
    // Show success message
    showNotification('WorkBlock updated and submitted for review');
}

// Show notification
function showNotification(message) {
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #10b981;
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 2000;
        animation: slideIn 0.3s ease;
    `;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Get edit status for a block
function getEditStatus(blockIndex) {
    const blockKey = getBlockKey(blockIndex, window.currentTimeline?.[blockIndex]);
    const edit = blockEdits[blockKey];
    
    if (!edit) return null;
    
    return {
        status: edit.status || 'draft',
        hasComments: (blockComments[blockKey] || []).length > 0,
        edit: edit
    };
}

// Apply edits to block data for display
function applyEditToBlock(block, blockIndex) {
    const blockKey = getBlockKey(blockIndex, block);
    const edit = blockEdits[blockKey];
    
    if (!edit) return block;
    
    // Create a copy and apply edits
    const editedBlock = { ...block };
    editedBlock.project_id = edit.project;
    editedBlock.client_id = edit.client;
    editedBlock.work_type = edit.work_type;
    editedBlock.billable_minutes = (block.duration * edit.billable_pct) / 100;
    editedBlock._edited = true;
    editedBlock._edit_status = edit.status;
    
    return editedBlock;
}

// Load edits on page load
loadEdits();
