// Date and Time Display
function updateDateTime() {
    const now = new Date();
    const dateOptions = { weekday: 'short', year: 'numeric', month: 'short', day: 'numeric' };
    document.getElementById('current-date').textContent = now.toLocaleDateString('en-US', dateOptions);
    const timeOptions = { hour: '2-digit', minute: '2-digit', second: '2-digit' };
    document.getElementById('current-time').textContent = now.toLocaleTimeString('en-US', timeOptions);
}

setInterval(updateDateTime, 1000);
updateDateTime();

// Load Stats and Logs
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        document.getElementById('total-registered').textContent = data.total;
        document.getElementById('present-today').textContent = data.present;
        document.getElementById('absent-today').textContent = data.absent;
        
        const tbody = document.getElementById('logs-body');
        tbody.innerHTML = '';
        
        if (data.logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; color:var(--text-muted);">No attendance recorded today yet.</td></tr>';
            return;
        }

        data.logs.forEach(log => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>
                    <div class="user-cell">
                        <div class="user-avatar">${log.initials}</div>
                        <span>${log.name}</span>
                    </div>
                </td>
                <td>${log.date}</td>
                <td>${log.time}</td>
                <td><span class="status-badge success">${log.status}</span></td>
            `;
            tbody.appendChild(tr);
        });
    } catch (error) {
        console.error("Error loading stats:", error);
    }
}

// Initial Load
document.addEventListener('DOMContentLoaded', loadStats);

// Modal Functionality
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if(modal) {
        modal.classList.add('active');
        
        if(modalId === 'attendance-modal') {
            startAttendanceScanner();
        }
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if(modal) {
        modal.classList.remove('active');
        
        if(modalId === 'attendance-modal') {
            stopAttendanceScanner(false); // Stop backend without closing modal again
        } else if (modalId === 'register-modal') {
            // Reset register modal state
            document.getElementById('register-video').style.display = 'none';
            document.getElementById('register-icon').style.display = 'block';
            document.getElementById('register-text').style.display = 'block';
            document.getElementById('register-video').src = '';
            document.getElementById('person-name').value = '';
            
            document.getElementById('register-footer').innerHTML = `
                <button class="btn btn-secondary" onclick="closeModal('register-modal')">Cancel</button>
                <button class="btn btn-primary" onclick="startRegisterCamera()">Start Camera</button>
            `;
            
            // Tell backend to stop if it was running
            fetch('/api/attendance/stop', { method: 'POST' });
        }
    }
}

window.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal-overlay')) {
        closeModal(e.target.id);
    }
});

// Sidebar active state
const navItems = document.querySelectorAll('.nav-item');
navItems.forEach(item => {
    item.addEventListener('click', function(e) {
        if(this.closest('.sidebar-bottom')) return;
        e.preventDefault();
        navItems.forEach(nav => nav.classList.remove('active'));
        this.classList.add('active');
    });
});

// --- API Interactions ---

let statInterval;

async function startRegisterCamera() {
    const nameInput = document.getElementById('person-name');
    const name = nameInput.value.trim();
    
    if(!name) {
        alert("Please enter a name first.");
        nameInput.focus();
        return;
    }
    
    try {
        const res = await fetch('/api/register/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: name })
        });
        
        const data = await res.json();
        if(data.success) {
            // Switch UI to show video
            document.getElementById('register-icon').style.display = 'none';
            document.getElementById('register-text').style.display = 'none';
            const vid = document.getElementById('register-video');
            vid.style.display = 'block';
            vid.src = '/video_feed?' + new Date().getTime(); // force reload
            
            // Change footer buttons
            document.getElementById('register-footer').innerHTML = `
                <button class="btn btn-secondary" onclick="closeModal('register-modal')">Cancel</button>
                <button class="btn btn-primary" onclick="captureFace()" style="background-color: var(--accent-green)">
                    <i class="fa-solid fa-camera"></i> Capture & Save
                </button>
            `;
        } else {
            alert(data.error);
        }
    } catch(e) {
        console.error(e);
        alert("Failed to start camera. Make sure the backend is running.");
    }
}

async function captureFace() {
    try {
        const res = await fetch('/api/register/capture', { method: 'POST' });
        const data = await res.json();
        
        if(data.success) {
            alert(data.message);
            closeModal('register-modal');
            loadStats();
        } else {
            alert(data.error);
        }
    } catch(e) {
        console.error(e);
        alert("Error capturing face.");
    }
}

async function startAttendanceScanner() {
    document.getElementById('scan-status-text').textContent = "Connecting to camera...";
    
    try {
        const res = await fetch('/api/attendance/start', { method: 'POST' });
        const data = await res.json();
        
        if(data.success) {
            document.getElementById('attendance-icon').style.display = 'none';
            document.getElementById('attendance-text').style.display = 'none';
            
            const vid = document.getElementById('attendance-video');
            vid.style.display = 'block';
            vid.src = '/video_feed?' + new Date().getTime();
            
            document.getElementById('scan-status-text').textContent = "Scanning for faces...";
            
            // Auto-refresh stats while scanning
            statInterval = setInterval(loadStats, 2000);
        } else {
            document.getElementById('scan-status-text').textContent = data.error || "Failed to start.";
            alert(data.error);
            closeModal('attendance-modal');
        }
    } catch(e) {
        console.error(e);
        document.getElementById('scan-status-text').textContent = "Backend not running.";
    }
}

async function stopAttendanceScanner(doClose = true) {
    if(statInterval) clearInterval(statInterval);
    
    try {
        await fetch('/api/attendance/stop', { method: 'POST' });
    } catch(e) { console.error(e); }
    
    if(doClose) {
        closeModal('attendance-modal');
    }
    
    // Reset UI
    document.getElementById('attendance-video').style.display = 'none';
    document.getElementById('attendance-video').src = '';
    document.getElementById('attendance-icon').style.display = 'block';
    document.getElementById('attendance-text').style.display = 'block';
    loadStats();
}

async function exportData() {
    try {
        const res = await fetch('/api/export');
        if (res.ok) {
            // Trigger download
            const blob = await res.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            // Provide a default filename, though headers might override
            a.download = `Attendance_Export.xlsx`; 
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            const data = await res.json();
            alert(data.error || "Could not export data.");
        }
    } catch(e) {
        console.error(e);
        alert("Error exporting data. Make sure the backend is running.");
    }
}
