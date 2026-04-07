let map, fireLayer, grids = [], currentStep = 0, interval = null, data = {};
let selectionMode = false, selectedMarker = null, rangeCircles = [];

function initializeApp() {
    // Initialize map
    map = L.map('map').setView([38, -120], 10);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    // Add click handler for location selection
    map.on('click', onMapClick);

    // Load simulation data
    loadSimulationData();
    
    // Setup event listeners
    setupEventListeners();
}

function loadSimulationData() {
    updateStatus('Loading simulation data...');
    
    fetch('/simulation_data')
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(res => {
            data = res;
            grids = data.grids;
            
            // Expose simulation data globally for charts
            window.simulationData = {
                fire_grids: data.grids,
                time_step: data.time_step || 10,
                bbox: data.bbox,
                grid_size: data.grid_size
            };
            
            // Set map bounds to simulation area
            const bounds = [[data.bbox[1], data.bbox[0]], [data.bbox[3], data.bbox[2]]];
            map.fitBounds(bounds);
            
            // Initialize visualization
            updateFireLayer(0);
            document.getElementById('timeSlider').max = grids.length - 1;
            
            updateStatus('Simulation data loaded successfully');
            updateSimulationInfo(0);
        })
        .catch(error => {
            console.error('Error loading simulation data:', error);
            updateStatus('Error loading simulation data: ' + error.message, 'error');
        });
}

function setupEventListeners() {
    document.getElementById('timeSlider').addEventListener('input', (e) => {
        currentStep = parseInt(e.target.value);
        updateFireLayer(currentStep);
        updateSimulationInfo(currentStep);
        
        // Update advanced visualizations
        if (typeof window.advancedViz !== 'undefined') {
            if (window.advancedViz.update3DVisualization) {
                window.advancedViz.update3DVisualization();
            }
            if (window.advancedViz.updateChartsCurrentTime) {
                window.advancedViz.updateChartsCurrentTime();
            }
        }
    });
}

function updateFireLayer(step) {
    if (fireLayer) {
        map.removeLayer(fireLayer);
    }
    
    if (!grids[step]) {
        console.error('No grid data for step:', step);
        return;
    }
    
    const grid = grids[step];
    const bounds = [[data.bbox[1], data.bbox[0]], [data.bbox[3], data.bbox[2]]];
    
    // Convert grid to heatmap points
    const heatPoints = [];
    for (let i = 0; i < grid.length; i++) {
        for (let j = 0; j < grid[i].length; j++) {
            if (grid[i][j] > 0) {
                const lat = bounds[0][0] + (i / data.grid_size) * (bounds[1][0] - bounds[0][0]);
                const lng = bounds[0][1] + (j / data.grid_size) * (bounds[1][1] - bounds[0][1]);
                heatPoints.push([lat, lng, grid[i][j]]);
            }
        }
    }
    
    if (heatPoints.length > 0) {
        fireLayer = L.heatLayer(heatPoints, {
            radius: 25,
            blur: 15,
            maxZoom: 17,
            gradient: {
                0.0: 'blue',
                0.2: 'cyan',
                0.4: 'lime',
                0.6: 'yellow',
                0.8: 'orange',
                1.0: 'red'
            }
        }).addTo(map);
    }
    
    document.getElementById('timeDisplay').textContent = step * (data.time_step || 10);
}

function updateSimulationInfo(step) {
    if (!grids[step]) return;
    
    const grid = grids[step];
    let activeFires = 0;
    let totalCells = 0;
    
    for (let i = 0; i < grid.length; i++) {
        for (let j = 0; j < grid[i].length; j++) {
            totalCells++;
            if (grid[i][j] > 0) {
                activeFires++;
            }
        }
    }
    
    const burnedPercentage = ((activeFires / totalCells) * 100).toFixed(2);
    
    document.getElementById('burnedArea').textContent = burnedPercentage + '%';
    document.getElementById('activeFires').textContent = activeFires;
    document.getElementById('windSpeed').textContent = data.wind_speed ? data.wind_speed + ' m/s' : 'N/A';
    
    // Update severity analysis if available
    if (data.severity_analysis) {
        const severity = data.severity_analysis;
        document.getElementById('severityLevel').textContent = severity.severity_level;
        document.getElementById('spreadRate').textContent = severity.avg_spread_rate.toFixed(2) + ' m/min';
        document.getElementById('maxRange').textContent = data.max_spread_range_km ? 
            data.max_spread_range_km.toFixed(2) + ' km' : 'N/A';
    }
}

function updateStatus(message, type = 'info') {
    const statusElement = document.getElementById('status');
    statusElement.textContent = message;
    
    // Remove existing status classes
    statusElement.classList.remove('status-info', 'status-warning', 'status-error', 'status-success');
    
    // Add appropriate status class
    statusElement.classList.add(`status-${type}`);
}

function showStatusMessage(message, type = 'info') {
    updateStatus(message, type);
    
    // Auto-clear after 5 seconds for non-error messages
    if (type !== 'error') {
        setTimeout(() => {
            const statusElement = document.getElementById('status');
            statusElement.textContent = '';
            statusElement.classList.remove('status-info', 'status-warning', 'status-error', 'status-success');
        }, 5000);
    }
}

function playSimulation() {
    if (interval) clearInterval(interval);
    
    const playBtn = document.getElementById('playBtn');
    playBtn.textContent = '⏸️ Pause';
    playBtn.onclick = pauseSimulation;
    
    interval = setInterval(() => {
        currentStep = (currentStep + 1) % grids.length;
        document.getElementById('timeSlider').value = currentStep;
        updateFireLayer(currentStep);
        updateSimulationInfo(currentStep);
        
        if (currentStep === grids.length - 1) {
            stopSimulation();
        }
    }, 800);
    
    updateStatus('Playing simulation...');
}

function pauseSimulation() {
    if (interval) {
        clearInterval(interval);
        interval = null;
    }
    
    const playBtn = document.getElementById('playBtn');
    playBtn.textContent = '▶️ Play';
    playBtn.onclick = playSimulation;
    
    updateStatus('Simulation paused');
}

function stopSimulation() {
    if (interval) {
        clearInterval(interval);
        interval = null;
    }
    
    const playBtn = document.getElementById('playBtn');
    playBtn.textContent = '▶️ Play';
    playBtn.onclick = playSimulation;
    
    updateStatus('Simulation stopped');
}

function resetSimulation() {
    stopSimulation();
    currentStep = 0;
    document.getElementById('timeSlider').value = 0;
    updateFireLayer(0);
    updateSimulationInfo(0);
    updateStatus('Simulation reset');
}

function onMapClick(e) {
    if (!selectionMode) return;
    
    const lat = e.latlng.lat;
    const lng = e.latlng.lng;
    
    // Remove previous marker and circles
    clearSelectionVisuals();
    
    // Add marker at clicked location
    selectedMarker = L.marker([lat, lng], {
        icon: L.divIcon({
            className: 'ignition-marker',
            html: '🔥',
            iconSize: [30, 30],
            iconAnchor: [15, 15]
        })
    }).addTo(map);
    
    // Run custom simulation
    runCustomSimulation(lat, lng);
}

function clearSelectionVisuals() {
    if (selectedMarker) {
        map.removeLayer(selectedMarker);
        selectedMarker = null;
    }
    
    rangeCircles.forEach(circle => {
        map.removeLayer(circle);
    });
    rangeCircles = [];
}

function toggleSelectionMode() {
    selectionMode = !selectionMode;
    const selectBtn = document.getElementById('selectLocationBtn');
    
    if (selectionMode) {
        selectBtn.textContent = '❌ Cancel Selection';
        selectBtn.classList.add('active');
        updateStatus('Click on the map to select an ignition point');
        map.getContainer().style.cursor = 'crosshair';
    } else {
        selectBtn.textContent = '📍 Select Location';
        selectBtn.classList.remove('active');
        updateStatus('Location selection cancelled');
        map.getContainer().style.cursor = '';
        clearSelectionVisuals();
    }
}

function runCustomSimulation(lat, lng) {
    updateStatus('Running simulation for selected location... This may take a moment.');
    
    const selectBtn = document.getElementById('selectLocationBtn');
    selectBtn.disabled = true;
    
    console.log('Sending custom simulation request:', { lat, lng });
    
    fetch('/run_custom_simulation', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ lat: lat, lng: lng })
    })
    .then(response => {
        console.log('Response status:', response.status);
        console.log('Response headers:', response.headers);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(result => {
        console.log('Simulation result:', result);
        
        if (result.success) {
            data = result.data;
            grids = data.grids;
            
            // Update global simulation data for charts
            window.simulationData = {
                fire_grids: data.grids,
                time_step: data.time_step || 10,
                bbox: data.bbox,
                grid_size: data.grid_size
            };
            
            // Reset visualization
            currentStep = 0;
            document.getElementById('timeSlider').value = 0;
            document.getElementById('timeSlider').max = grids.length - 1;
            
            updateFireLayer(0);
            updateSimulationInfo(0);
            
            // Show spread range circles
            displaySpreadRange();
            
            // Update charts if visible
            if (typeof window.advancedViz !== 'undefined' && window.advancedViz.updateChartsWithSimulationData) {
                window.advancedViz.updateChartsWithSimulationData();
            }
            
            // Exit selection mode
            selectionMode = false;
            selectBtn.textContent = '📍 Select Location';
            selectBtn.classList.remove('active');
            map.getContainer().style.cursor = '';
            
            updateStatus(`Simulation completed! Fire severity: ${data.severity_analysis.severity_level}`);
        } else {
            updateStatus('Error running simulation: ' + result.error);
        }
    })
    .catch(error => {
        console.error('Fetch error details:', error);
        updateStatus('Error running custom simulation: ' + error.message);
    })
    .finally(() => {
        selectBtn.disabled = false;
    });
}

function displaySpreadRange() {
    if (!data.spread_zones || data.spread_zones.length === 0) return;
    
    // Clear existing range circles
    rangeCircles.forEach(circle => map.removeLayer(circle));
    rangeCircles = [];
    
    data.spread_zones.forEach((zone, index) => {
        // Convert grid coordinates back to lat/lng
        const lat = data.bbox[1] + (zone.ignition_point[0] / data.grid_size) * (data.bbox[3] - data.bbox[1]);
        const lng = data.bbox[0] + (zone.ignition_point[1] / data.grid_size) * (data.bbox[2] - data.bbox[0]);
        
        // Create circles for max and average spread
        const maxCircle = L.circle([lat, lng], {
            radius: zone.max_spread_km * 1000, // Convert km to meters
            color: '#ff4444',
            fillColor: '#ff4444',
            fillOpacity: 0.1,
            weight: 2,
            dashArray: '5, 5'
        }).addTo(map);
        
        const avgCircle = L.circle([lat, lng], {
            radius: zone.avg_spread_km * 1000,
            color: '#ffaa00',
            fillColor: '#ffaa00',
            fillOpacity: 0.15,
            weight: 2
        }).addTo(map);
        
        // Add popup with information
        maxCircle.bindPopup(`
            <strong>Fire Spread Analysis</strong><br>
            Max Range: ${zone.max_spread_km.toFixed(2)} km<br>
            Avg Range: ${zone.avg_spread_km.toFixed(2)} km<br>
            Severity: ${data.severity_analysis.severity_level}
        `);
        
        rangeCircles.push(maxCircle, avgCircle);
    });
}

function runNewSimulation() {
    updateStatus('Running new simulation... This may take a moment.');
    
    const newSimBtn = document.getElementById('newSimBtn');
    newSimBtn.disabled = true;
    newSimBtn.textContent = '⏳ Running...';
    
    // Clear any custom selection visuals
    clearSelectionVisuals();
    
    fetch('/run_new_simulation', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(result => {
        if (result.success) {
            data = result.data;
            grids = data.grids;
            
            // Update global simulation data for charts
            window.simulationData = {
                fire_grids: data.grids,
                time_step: data.time_step || 10,
                bbox: data.bbox,
                grid_size: data.grid_size
            };
            
            // Reset visualization
            currentStep = 0;
            document.getElementById('timeSlider').value = 0;
            document.getElementById('timeSlider').max = grids.length - 1;
            
            updateFireLayer(0);
            updateSimulationInfo(0);
            
            // Update charts if visible
            if (typeof window.advancedViz !== 'undefined' && window.advancedViz.updateChartsWithSimulationData) {
                window.advancedViz.updateChartsWithSimulationData();
            }
            
            updateStatus('New simulation completed successfully!');
        } else {
            updateStatus('Error running simulation: ' + result.error);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        updateStatus('Error running new simulation: ' + error.message);
    })
    .finally(() => {
        newSimBtn.disabled = false;
        newSimBtn.textContent = '🔥 New Simulation';
    });
}

// Map search: accepts "lat,lng" or a place name (uses Nominatim)
(function () {
    const input = document.getElementById('map-search-input');
    const btn = document.getElementById('map-search-btn');
    let searchMarker = null;

    async function geocode(query) {
        // Try multiple queries with different parameters for better international support
        const queries = [
            { q: query, countrycodes: 'in' },  // First try India-specific
            { q: query },                       // Then try globally
            { q: query + ' India' }             // Then try with "India" appended
        ];

        for (const params of queries) {
            try {
                const url = 'https://nominatim.openstreetmap.org/search?format=json&limit=3&' + 
                    Object.keys(params).map(k => k + '=' + encodeURIComponent(params[k])).join('&');
                
                const resp = await fetch(url, {
                    headers: {
                        'Accept': 'application/json',
                        'User-Agent': 'wildfire-simulation/1.0'
                    }
                });

                if (!resp.ok) continue;
                
                const data = await resp.json();
                if (data && data.length > 0) {
                    // Return the best match (first result)
                    return { 
                        lat: parseFloat(data[0].lat), 
                        lon: parseFloat(data[0].lon), 
                        display_name: data[0].display_name 
                    };
                }
            } catch (e) {
                console.error('Geocoding attempt error:', e);
                continue;
            }
        }
        return null;
    }

    function parseLatLng(text) {
        const parts = text.split(',').map(s => s.trim());
        if (parts.length === 2) {
            const lat = parseFloat(parts[0]);
            const lng = parseFloat(parts[1]);
            if (!Number.isNaN(lat) && !Number.isNaN(lng)) return { lat, lon: lng };
        }
        return null;
    }

    async function doSearch() {
        const q = input.value && input.value.trim();
        if (!q) {
            alert('Please enter a place name or coordinates (lat,lng)');
            return;
        }

        btn.disabled = true;
        btn.textContent = 'Searching...';

        // If input looks like "lat,lng" use it directly
        const direct = parseLatLng(q);
        let target = null;
        if (direct) {
            target = direct;
        } else {
            target = await geocode(q);
            if (!target) {
                alert('Location "' + q + '" not found. Try:\n- Different spelling\n- "lat,lng" format (e.g., 9.23,-77.75)\n- A nearby city name');
                btn.disabled = false;
                btn.textContent = 'Search';
                return;
            }
        }

        // Center map on location
        if (typeof map !== 'undefined') {
            const latlng = [target.lat, target.lon];
            map.setView(latlng, 13);

            // Remove previous marker if exists
            if (searchMarker) {
                map.removeLayer(searchMarker);
                searchMarker = null;
            }

            // Add new marker at search location
            searchMarker = L.marker(latlng, {
                title: target.display_name || 'Search Result',
                icon: L.icon({
                    iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-blue.png',
                    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
                    iconSize: [25, 41],
                    iconAnchor: [12, 41],
                    popupAnchor: [1, -34],
                    shadowSize: [41, 41]
                })
            }).addTo(map);

            if (target.display_name) {
                searchMarker.bindPopup('<strong>' + target.display_name + '</strong><br><small>' + target.lat.toFixed(4) + ', ' + target.lon.toFixed(4) + '</small>').openPopup();
            }

            updateStatus('✓ Found: ' + (target.display_name || target.lat + ', ' + target.lon));
        } else {
            console.warn('Map object not found on window');
        }

        btn.disabled = false;
        btn.textContent = 'Search';
        input.focus();
    }

    btn.addEventListener('click', doSearch);
    input.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') doSearch();
    });
})();

