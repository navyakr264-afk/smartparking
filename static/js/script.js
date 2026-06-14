/**
 * Bhoomi - Smart Parking Dashboard Client Logic
 * Author: Antigravity AI
 * Description:
 *     Handles real-time polling of status and log APIs, visualizes the 
 *     10-slot parking grid, formats event logs, and connects UI buttons 
 *     to the manual simulation API.
 */

document.addEventListener('DOMContentLoaded', () => {
    // UI Elements
    const totalSlotsEl = document.getElementById('total-slots');
    const occupiedSlotsEl = document.getElementById('occupied-slots');
    const occupiedProgressEl = document.getElementById('occupied-progress');
    const occupiedPercentEl = document.getElementById('occupied-percent');
    
    const availableSlotsEl = document.getElementById('available-slots');
    const availableProgressEl = document.getElementById('available-progress');
    const availablePercentEl = document.getElementById('available-percent');
    
    const statusTextEl = document.getElementById('status-text');
    const statusIconBoxEl = document.getElementById('status-icon-box');
    const statusIconEl = document.getElementById('status-icon');
    const statusGlowEl = document.getElementById('status-glow-indicator');
    const statusDetailEl = document.getElementById('status-detail-text');
    const systemBadgeEl = document.getElementById('system-badge');
    const lastUpdatedEl = document.getElementById('last-updated-text');
    
    const parkingGridEl = document.getElementById('parking-grid');
    const logsListEl = document.getElementById('logs-list');
    const logCountEl = document.getElementById('log-count');
    
    const btnSimulateEntry = document.getElementById('btn-simulate-entry');
    const btnSimulateExit = document.getElementById('btn-simulate-exit');

    // Local state caching to optimize DOM updates
    let cacheState = {
        total: -1,
        occupied: -1,
        available: -1,
        status: '',
        lastUpdated: ''
    };
    
    let lastLogId = -1;

    // Initialize Dashboard
    function init() {
        // Run initial data fetch
        updateDashboard();
        
        // Setup Polling (every 1.5 seconds)
        setInterval(updateDashboard, 1500);
        
        // Bind Simulation Buttons
        btnSimulateEntry.addEventListener('click', () => triggerSimulation('ENTRY'));
        btnSimulateExit.addEventListener('click', () => triggerSimulation('EXIT'));
    }

    /**
     * Fetches current status and logs, then updates the UI.
     */
    async function updateDashboard() {
        try {
            const [statusResponse, logsResponse] = await Promise.all([
                fetch('/api/status'),
                fetch('/api/logs?limit=10')
            ]);

            if (!statusResponse.ok || !logsResponse.ok) {
                throw new Error("HTTP error retrieving dashboard data.");
            }

            const statusData = await statusResponse.json();
            const logsData = await logsResponse.json();

            // 1. Update status cards (only if data has changed)
            if (hasStateChanged(statusData)) {
                updateStatusUI(statusData);
                updateParkingGrid(statusData.occupied, statusData.total);
            }

            // 2. Update activity logs
            updateLogsUI(logsData);

        } catch (error) {
            console.error("[Poll Error] Error updating dashboard:", error);
            // Indicate connection status error
            const connectionText = document.querySelector('.status-text');
            const connectionDot = document.querySelector('.status-dot');
            if (connectionText && connectionDot) {
                connectionText.textContent = "Reconnecting...";
                connectionText.classList.add('text-warning');
                connectionText.classList.remove('text-muted');
                connectionDot.className = "status-dot pulsing-yellow-dot me-2";
            }
        }
    }

    /**
     * Checks if API response state is different from cached state.
     */
    function hasStateChanged(newData) {
        return (
            newData.total !== cacheState.total ||
            newData.occupied !== cacheState.occupied ||
            newData.available !== cacheState.available ||
            newData.status !== cacheState.status ||
            newData.last_updated !== cacheState.lastUpdated
        );
    }

    /**
     * Updates all metric text cards and progress bars.
     */
    function updateStatusUI(data) {
        // Update Cache
        cacheState.total = data.total;
        cacheState.occupied = data.occupied;
        cacheState.available = data.available;
        cacheState.status = data.status;
        cacheState.lastUpdated = data.last_updated;

        // Reset connection status indicators
        const connectionText = document.querySelector('.status-text');
        const connectionDot = document.querySelector('.status-dot');
        if (connectionText && connectionDot) {
            connectionText.textContent = "Live updates active";
            connectionText.classList.remove('text-warning');
            connectionText.classList.add('text-muted');
            connectionDot.className = "status-dot pulsing-green-dot me-2";
        }

        // Total Capacity Card
        totalSlotsEl.textContent = data.total;

        // Occupied Slots Card
        occupiedSlotsEl.textContent = data.occupied;
        const occupiedPct = Math.round((data.occupied / data.total) * 100);
        occupiedPercentEl.textContent = `${occupiedPct}% filled`;
        occupiedProgressEl.style.width = `${occupiedPct}%`;
        occupiedProgressEl.setAttribute('aria-valuenow', occupiedPct);

        // Available Slots Card
        availableSlotsEl.textContent = data.available;
        const availablePct = Math.round((data.available / data.total) * 100);
        availablePercentEl.textContent = `${availablePct}% free`;
        availableProgressEl.style.width = `${availablePct}%`;
        availableProgressEl.setAttribute('aria-valuenow', availablePct);

        // Format last updated timestamp nicely
        if (data.last_updated) {
            const timeStr = data.last_updated.split(' ')[1] || data.last_updated;
            lastUpdatedEl.textContent = `Updated: ${timeStr}`;
        } else {
            lastUpdatedEl.textContent = "-";
        }

        // Status Card & Navbar Badges
        statusTextEl.textContent = data.status;
        
        if (data.status === 'FULL') {
            // FULL state stylings (Red theme)
            systemBadgeEl.textContent = "FULL";
            systemBadgeEl.className = "badge badge-glow bg-danger py-2 px-3 rounded-pill text-uppercase";
            
            statusIconBoxEl.className = "metric-icon-box bg-danger-transparent text-danger";
            statusIconEl.className = "bi bi-exclamation-triangle-fill";
            
            statusGlowEl.className = "indicator-glow-ring me-2 bg-danger";
            statusDetailEl.textContent = "Parking lot is completely occupied";
        } else {
            // AVAILABLE state stylings (Green theme)
            systemBadgeEl.textContent = "AVAILABLE";
            systemBadgeEl.className = "badge badge-glow bg-success py-2 px-3 rounded-pill text-uppercase";
            
            statusIconBoxEl.className = "metric-icon-box bg-success-transparent text-success";
            statusIconEl.className = "bi bi-check-circle-fill";
            
            statusGlowEl.className = "indicator-glow-ring me-2 bg-success";
            statusDetailEl.textContent = "Spaces are ready for parking";
        }
    }

    /**
     * Renders the interactive 10 parking slots.
     * Sequentially occupies slots from 1 to 'occupied'.
     */
    function updateParkingGrid(occupiedCount, totalCount) {
        parkingGridEl.innerHTML = '';
        
        for (let i = 1; i <= totalCount; i++) {
            const col = document.createElement('div');
            col.className = 'col';

            const slot = document.createElement('div');
            
            if (i <= occupiedCount) {
                // Occupied slot (displays car)
                slot.className = 'parking-slot occupied';
                slot.innerHTML = `
                    <span class="slot-num">SLOT ${i}</span>
                    <div class="car-wrapper">
                        <i class="bi bi-car-front-fill"></i>
                    </div>
                `;
            } else {
                // Free slot (vacant indicator)
                slot.className = 'parking-slot free';
                slot.innerHTML = `
                    <span class="slot-num">SLOT ${i}</span>
                    <div class="car-wrapper">
                        <i class="bi bi-car-front-fill"></i>
                    </div>
                `;
            }
            
            col.appendChild(slot);
            parkingGridEl.appendChild(col);
        }
    }

    /**
     * Formats and displays recent activity logs list.
     */
    function updateLogsUI(logs) {
        logCountEl.textContent = `${logs.length} events`;

        if (logs.length === 0) {
            logsListEl.innerHTML = `
                <div class="text-center py-4 text-muted">
                    <i class="bi bi-database-x fs-4 d-block mb-1"></i>
                    <p class="mb-0 small">No activity logs recorded yet.</p>
                </div>
            `;
            return;
        }

        // Build log items HTML
        let html = '';
        logs.forEach(log => {
            const isEntry = log.event_type === 'ENTRY';
            
            // Icon layout
            const iconClass = isEntry ? 'bi bi-box-arrow-in-right' : 'bi bi-box-arrow-left-out';
            const bgClass = isEntry ? 'bg-entry-event' : 'bg-exit-event';
            const badgeText = isEntry ? 'VEHICLE ENTERED' : 'VEHICLE EXITED';
            const detailsText = isEntry ? 'Occupancy increased by 1 slot' : 'Occupancy decreased by 1 slot';

            // Extract time
            let timeStr = log.timestamp;
            try {
                const parts = log.timestamp.split(' ');
                timeStr = parts[1] || log.timestamp;
            } catch(e) {}

            html += `
                <div class="log-item d-flex align-items-center" id="log-row-${log.id}">
                    <div class="log-icon-wrapper ${bgClass} me-3">
                        <i class="${iconClass}"></i>
                    </div>
                    <div class="flex-grow-1 min-w-0">
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <span class="small font-weight-bold text-white tracking-wide">${badgeText}</span>
                            <span class="text-muted small">${timeStr}</span>
                        </div>
                        <p class="text-muted small mb-0 text-truncate">${detailsText}</p>
                    </div>
                </div>
            `;
        });

        // Set the logs list HTML
        logsListEl.innerHTML = html;

        // Keep track of the latest log ID to potentially flash new entries
        if (logs.length > 0 && logs[0].id > lastLogId) {
            if (lastLogId !== -1) {
                // A new log has arrived! Animate/flash the first log item.
                const newRow = document.getElementById(`log-row-${logs[0].id}`);
                if (newRow) {
                    newRow.style.boxShadow = "0 0 15px rgba(245, 158, 11, 0.4)";
                    newRow.style.borderColor = "var(--color-warning)";
                    setTimeout(() => {
                        newRow.style.boxShadow = "none";
                        newRow.style.borderColor = "rgba(255, 255, 255, 0.05)";
                    }, 1500);
                }
            }
            lastLogId = logs[0].id;
        }
    }

    /**
     * Triggers simulated entry/exit events on click.
     * Performs request and updates dashboard instantaneously.
     */
    async function triggerSimulation(event) {
        // Temporal button loading states
        const activeBtn = event === 'ENTRY' ? btnSimulateEntry : btnSimulateExit;
        const originalContent = activeBtn.innerHTML;
        activeBtn.disabled = true;
        activeBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span> Sending...`;

        try {
            const response = await fetch('/api/simulate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ event: event })
            });

            const responseData = await response.json();
            
            if (!response.ok) {
                // Handle logical errors (like full or empty lot)
                throw new Error(responseData.error || "Failed simulation request");
            }

            // Immediately poll updates to reflect status change
            await updateDashboard();

        } catch (error) {
            console.warn("[Simulate Fail]", error.message);
            // Flash button red as failure feedback
            activeBtn.className = event === 'ENTRY' ? 'btn btn-danger flex-fill py-2 px-3' : 'btn btn-danger flex-fill py-2 px-3';
            activeBtn.innerHTML = `<i class="bi bi-x-circle-fill me-2"></i> ${error.message}`;
            
            // Revert button status back to normal after delay
            setTimeout(() => {
                activeBtn.className = event === 'ENTRY' ? 'btn btn-simulate-entry flex-fill py-2 px-3' : 'btn btn-simulate-exit flex-fill py-2 px-3';
                activeBtn.innerHTML = originalContent;
                activeBtn.disabled = false;
            }, 2000);
            return;
        }

        // Restore button back to normal
        activeBtn.innerHTML = originalContent;
        activeBtn.disabled = false;
    }

    // Run initialization
    init();
});
