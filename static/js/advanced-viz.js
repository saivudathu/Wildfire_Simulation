/**
 * Advanced Visualization Features for Wildfire Simulation
 * Includes weather overlay, 3D terrain, evacuation planning, and time-series charts
 */

// Global variables for advanced features
let weatherOverlayActive = false;
let terrain3DActive = false;
let evacuationMode = false;
let chartsVisible = false;
let weatherLayers = {};
let evacuationData = {
    zones: [],
    routes: [],
    safeZones: []
};
let fireMetricsChart = null;
let weatherChart = null;
let scene, camera, renderer, controls;
let terrainMesh = null;

// Initialize advanced features when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('Advanced visualization features initialized');
});

// Weather overlay functionality
function toggleWeatherOverlay() {
    weatherOverlayActive = !weatherOverlayActive;
    const panel = document.getElementById('weather-panel');
    const btn = document.getElementById('weatherOverlayBtn');
    
    if (weatherOverlayActive) {
        panel.style.display = 'block';
        btn.style.background = '#4CAF50';
        loadWeatherData();
    } else {
        panel.style.display = 'none';
        btn.style.background = '';
        clearWeatherLayers();
    }
}

async function loadWeatherData() {
    try {
        if (typeof showStatusMessage === 'function') {
            showStatusMessage('Loading weather data...', 'info');
        } else {
            console.log('Loading weather data...');
        }
        
        // Get current map bounds
        const bounds = map.getBounds();
        const center = map.getCenter();
        
        const response = await fetch('/api/weather', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                lat: center.lat,
                lng: center.lng,
                bounds: {
                    north: bounds.getNorth(),
                    south: bounds.getSouth(),
                    east: bounds.getEast(),
                    west: bounds.getWest()
                }
            })
        });
        
        const weatherData = await response.json();
        displayWeatherOverlay(weatherData);
        updateWeatherInfo(weatherData);
        
        if (typeof showStatusMessage === 'function') {
            showStatusMessage('Weather data loaded successfully', 'success');
        } else {
            console.log('Weather data loaded successfully');
        }
    } catch (error) {
        console.error('Error loading weather data:', error);
        if (typeof showStatusMessage === 'function') {
            showStatusMessage('Failed to load weather data', 'error');
        } else {
            console.error('Failed to load weather data');
        }
    }
}

function displayWeatherOverlay(weatherData) {
    // Wind layer
    if (document.getElementById('windLayer').checked) {
        addWindLayer(weatherData.wind);
    }
    
    // Temperature layer
    if (document.getElementById('temperatureLayer').checked) {
        addTemperatureLayer(weatherData.temperature);
    }
    
    // Humidity layer
    if (document.getElementById('humidityLayer').checked) {
        addHumidityLayer(weatherData.humidity);
    }
    
    // Precipitation layer
    if (document.getElementById('precipitationLayer').checked) {
        addPrecipitationLayer(weatherData.precipitation);
    }
}

function addWindLayer(windData) {
    if (weatherLayers.wind) {
        map.removeLayer(weatherLayers.wind);
    }
    
    const windMarkers = [];
    const gridSize = 0.05; // degrees
    
    for (let lat = windData.bounds.south; lat <= windData.bounds.north; lat += gridSize) {
        for (let lng = windData.bounds.west; lng <= windData.bounds.east; lng += gridSize) {
            const windSpeed = windData.speed + Math.random() * 5 - 2.5;
            const windDir = windData.direction + Math.random() * 30 - 15;
            
            if (windSpeed > 2) { // Only show significant wind
                const arrow = L.divIcon({
                    html: `<div class="wind-arrow" style="transform: rotate(${windDir}deg);">➤</div>`,
                    iconSize: [20, 20],
                    className: 'weather-layer'
                });
                
                windMarkers.push(L.marker([lat, lng], { icon: arrow }));
            }
        }
    }
    
    weatherLayers.wind = L.layerGroup(windMarkers).addTo(map);
}

function addTemperatureLayer(tempData) {
    if (weatherLayers.temperature) {
        map.removeLayer(weatherLayers.temperature);
    }
    
    const tempMarkers = [];
    const gridSize = 0.1;
    
    for (let lat = tempData.bounds.south; lat <= tempData.bounds.north; lat += gridSize) {
        for (let lng = tempData.bounds.west; lng <= tempData.bounds.east; lng += gridSize) {
            const temp = tempData.value + Math.random() * 10 - 5;
            
            const tempIcon = L.divIcon({
                html: `<div class="temperature-marker">${Math.round(temp)}°</div>`,
                iconSize: [30, 15],
                className: 'weather-layer'
            });
            
            tempMarkers.push(L.marker([lat, lng], { icon: tempIcon }));
        }
    }
    
    weatherLayers.temperature = L.layerGroup(tempMarkers).addTo(map);
}

function addHumidityLayer(humidityData) {
    // Create humidity heatmap overlay
    const humidityOverlay = L.rectangle(
        [[humidityData.bounds.south, humidityData.bounds.west], 
         [humidityData.bounds.north, humidityData.bounds.east]], 
        {
            color: '#0066cc',
            fillColor: '#0066cc',
            fillOpacity: humidityData.value / 200, // 0-100% humidity -> 0-0.5 opacity
            weight: 0
        }
    );
    
    weatherLayers.humidity = humidityOverlay.addTo(map);
}

function addPrecipitationLayer(precipData) {
    if (precipData.value > 0) {
        const precipOverlay = L.rectangle(
            [[precipData.bounds.south, precipData.bounds.west], 
             [precipData.bounds.north, precipData.bounds.east]], 
            {
                color: '#004080',
                fillColor: '#004080',
                fillOpacity: Math.min(precipData.value / 10, 0.7),
                weight: 1,
                dashArray: '5, 5'
            }
        );
        
        weatherLayers.precipitation = precipOverlay.addTo(map);
    }
}

function clearWeatherLayers() {
    Object.values(weatherLayers).forEach(layer => {
        if (layer) map.removeLayer(layer);
    });
    weatherLayers = {};
}

function updateWeatherInfo(weatherData) {
    document.getElementById('temperature').textContent = `${weatherData.temperature.value}°C`;
    document.getElementById('humidity').textContent = `${weatherData.humidity.value}%`;
    document.getElementById('windDirection').textContent = `${weatherData.wind.direction}°`;
    document.getElementById('windSpeed').textContent = `${weatherData.wind.speed} km/h`;
}

// 3D Terrain Visualization
function toggle3DTerrain() {
    terrain3DActive = !terrain3DActive;
    const mapDiv = document.getElementById('map');
    const terrain3DDiv = document.getElementById('terrain3d');
    const btn = document.getElementById('terrainViewBtn');
    
    if (terrain3DActive) {
        mapDiv.style.display = 'none';
        terrain3DDiv.style.display = 'block';
        btn.style.background = '#4CAF50';
        init3DTerrain();
    } else {
        mapDiv.style.display = 'block';
        terrain3DDiv.style.display = 'none';
        btn.style.background = '';
        cleanup3DTerrain();
    }
}

function init3DTerrain() {
    const container = document.getElementById('terrain3d');
    
    // Scene setup
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x87CEEB); // Sky blue
    
    // Camera setup
    camera = new THREE.PerspectiveCamera(75, container.clientWidth / container.clientHeight, 0.1, 1000);
    camera.position.set(0, 50, 100);
    
    // Renderer setup
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(renderer.domElement);
    
    // Controls
    controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.05;
    
    // Lighting
    const ambientLight = new THREE.AmbientLight(0x404040, 0.6);
    scene.add(ambientLight);
    
    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
    directionalLight.position.set(50, 100, 50);
    directionalLight.castShadow = true;
    scene.add(directionalLight);
    
    // Create terrain
    createTerrain();
    
    // Add fire visualization if simulation data exists
    if (window.simulationData && window.simulationData.fire_grids) {
        add3DFireVisualization();
    }
    
    // Animation loop
    animate3D();
    
    // Add terrain controls
    addTerrainControls();
}

function createTerrain() {
    const size = 100;
    const segments = 64;
    
    // Create heightmap
    const geometry = new THREE.PlaneGeometry(size, size, segments, segments);
    const vertices = geometry.attributes.position.array;
    
    // Generate terrain heights using noise
    for (let i = 0; i < vertices.length; i += 3) {
        const x = vertices[i];
        const z = vertices[i + 1];
        
        // Simple terrain generation
        const height = Math.sin(x * 0.1) * Math.cos(z * 0.1) * 5 + 
                      Math.random() * 3 - 1.5;
        vertices[i + 2] = height;
    }
    
    geometry.computeVertexNormals();
    
    // Terrain material
    const material = new THREE.MeshLambertMaterial({
        color: 0x4a7c59,
        wireframe: false
    });
    
    terrainMesh = new THREE.Mesh(geometry, material);
    terrainMesh.rotation.x = -Math.PI / 2;
    terrainMesh.receiveShadow = true;
    scene.add(terrainMesh);
}

function add3DFireVisualization() {
    const currentStep = parseInt(document.getElementById('timeSlider').value);
    const fireGrid = window.simulationData.fire_grids[currentStep];
    
    if (!fireGrid) return;
    
    // Remove existing fire particles
    const existingFire = scene.getObjectByName('fireParticles');
    if (existingFire) scene.remove(existingFire);
    
    // Create fire particle system
    const fireGeometry = new THREE.BufferGeometry();
    const firePositions = [];
    const fireColors = [];
    
    const gridSize = fireGrid.length;
    const spacing = 100 / gridSize;
    
    for (let i = 0; i < gridSize; i++) {
        for (let j = 0; j < gridSize; j++) {
            const intensity = fireGrid[i][j];
            if (intensity > 0.1) {
                const x = (i - gridSize / 2) * spacing;
                const z = (j - gridSize / 2) * spacing;
                const y = 2 + intensity * 10;
                
                firePositions.push(x, y, z);
                
                // Color based on intensity
                const red = Math.min(1, intensity * 2);
                const green = Math.max(0, intensity - 0.5) * 2;
                fireColors.push(red, green, 0);
            }
        }
    }
    
    fireGeometry.setAttribute('position', new THREE.Float32BufferAttribute(firePositions, 3));
    fireGeometry.setAttribute('color', new THREE.Float32BufferAttribute(fireColors, 3));
    
    const fireMaterial = new THREE.PointsMaterial({
        size: 2,
        vertexColors: true,
        transparent: true,
        opacity: 0.8
    });
    
    const fireParticles = new THREE.Points(fireGeometry, fireMaterial);
    fireParticles.name = 'fireParticles';
    scene.add(fireParticles);
}

function animate3D() {
    if (!terrain3DActive) return;
    
    requestAnimationFrame(animate3D);
    
    if (controls) controls.update();
    if (renderer && scene && camera) {
        renderer.render(scene, camera);
    }
}

function cleanup3DTerrain() {
    if (renderer) {
        const container = document.getElementById('terrain3d');
        if (container && renderer.domElement) {
            container.removeChild(renderer.domElement);
        }
        renderer.dispose();
        renderer = null;
    }
    
    if (scene) {
        scene.clear();
        scene = null;
    }
    
    camera = null;
    controls = null;
    terrainMesh = null;
}

function addTerrainControls() {
    const controlsDiv = document.createElement('div');
    controlsDiv.className = 'terrain-controls active';
    controlsDiv.innerHTML = `
        <h4>3D Controls</h4>
        <p>Mouse: Rotate view</p>
        <p>Wheel: Zoom</p>
        <p>Right-click: Pan</p>
        <button onclick="resetCamera()">Reset View</button>
    `;
    
    document.getElementById('terrain3d').appendChild(controlsDiv);
}

function resetCamera() {
    if (camera && controls) {
        camera.position.set(0, 50, 100);
        controls.reset();
    }
}

// Evacuation Route Planning
function toggleEvacuationRoutes() {
    evacuationMode = !evacuationMode;
    const panel = document.getElementById('evacuation-panel');
    const btn = document.getElementById('evacuationBtn');
    
    if (evacuationMode) {
        panel.style.display = 'block';
        btn.style.background = '#4CAF50';
        showStatusMessage('Click on map to add evacuation zones', 'info');
    } else {
        panel.style.display = 'none';
        btn.style.background = '';
        clearEvacuationData();
    }
}

function addEvacuationZone() {
    showStatusMessage('Click on the map to place evacuation zone center', 'info');
    
    map.once('click', function(e) {
        const zone = L.circle(e.latlng, {
            radius: 1000, // 1km radius
            className: 'evacuation-zone',
            color: '#ff0000',
            fillColor: '#ff0000',
            fillOpacity: 0.3
        }).addTo(map);
        
        evacuationData.zones.push({
            center: e.latlng,
            radius: 1000,
            layer: zone
        });
        
        updateEvacuationInfo();
        showStatusMessage('Evacuation zone added', 'success');
    });
}

function calculateRoutes() {
    if (evacuationData.zones.length === 0) {
        showStatusMessage('Add evacuation zones first', 'warning');
        return;
    }
    
    showStatusMessage('Calculating evacuation routes...', 'info');
    
    // Clear existing routes
    evacuationData.routes.forEach(route => map.removeLayer(route.layer));
    evacuationData.routes = [];
    
    // Add some safe zones (hospitals, fire stations, etc.)
    const safeZones = [
        { lat: 37.7849, lng: -122.4094, name: 'Hospital' },
        { lat: 37.7649, lng: -122.4394, name: 'Fire Station' },
        { lat: 37.7949, lng: -122.3894, name: 'Community Center' }
    ];
    
    safeZones.forEach(safe => {
        const safeZone = L.circle([safe.lat, safe.lng], {
            radius: 500,
            className: 'safe-zone',
            color: '#00ff00',
            fillColor: '#00ff00',
            fillOpacity: 0.2
        }).addTo(map);
        
        safeZone.bindPopup(`Safe Zone: ${safe.name}`);
        
        evacuationData.safeZones.push({
            location: { lat: safe.lat, lng: safe.lng },
            name: safe.name,
            layer: safeZone
        });
        
        // Calculate routes from each evacuation zone to this safe zone
        evacuationData.zones.forEach(zone => {
            const route = L.polyline([
                [zone.center.lat, zone.center.lng],
                [safe.lat, safe.lng]
            ], {
                color: '#00ff00',
                weight: 4,
                opacity: 0.8,
                dashArray: '10, 10'
            }).addTo(map);
            
            evacuationData.routes.push({
                from: zone.center,
                to: { lat: safe.lat, lng: safe.lng },
                layer: route
            });
        });
    });
    
    updateEvacuationInfo();
    showStatusMessage('Evacuation routes calculated', 'success');
}

function clearEvacuationData() {
    // Clear zones
    evacuationData.zones.forEach(zone => map.removeLayer(zone.layer));
    evacuationData.zones = [];
    
    // Clear routes
    evacuationData.routes.forEach(route => map.removeLayer(route.layer));
    evacuationData.routes = [];
    
    // Clear safe zones
    evacuationData.safeZones.forEach(zone => map.removeLayer(zone.layer));
    evacuationData.safeZones = [];
    
    updateEvacuationInfo();
}

function updateEvacuationInfo() {
    const info = document.getElementById('evacuation-info');
    info.innerHTML = `
        <strong>Evacuation Zones:</strong> ${evacuationData.zones.length}<br>
        <strong>Safe Zones:</strong> ${evacuationData.safeZones.length}<br>
        <strong>Routes:</strong> ${evacuationData.routes.length}<br>
        <strong>Estimated Capacity:</strong> ${evacuationData.zones.length * 1000} people
    `;
}

// Time-series Charts
function toggleCharts() {
    chartsVisible = !chartsVisible;
    const panel = document.getElementById('charts-panel');
    const btn = document.getElementById('chartsBtn');
    
    if (chartsVisible) {
        panel.style.display = 'block';
        btn.style.background = '#4CAF50';
        initializeCharts();
    } else {
        panel.style.display = 'none';
        btn.style.background = '';
        destroyCharts();
    }
}

function initializeCharts() {
    // Fire Metrics Chart
    const fireCtx = document.getElementById('fireMetricsChart').getContext('2d');
    fireMetricsChart = new Chart(fireCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Burned Area (%)',
                data: [],
                borderColor: '#ff6b6b',
                backgroundColor: 'rgba(255, 107, 107, 0.1)',
                tension: 0.4
            }, {
                label: 'Fire Intensity',
                data: [],
                borderColor: '#ff9800',
                backgroundColor: 'rgba(255, 152, 0, 0.1)',
                tension: 0.4
            }, {
                label: 'Spread Rate (km/h)',
                data: [],
                borderColor: '#f44336',
                backgroundColor: 'rgba(244, 67, 54, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Fire Progression Metrics'
                }
            }
        }
    });
    
    // Weather Chart
    const weatherCtx = document.getElementById('weatherChart').getContext('2d');
    weatherChart = new Chart(weatherCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Temperature (°C)',
                data: [],
                borderColor: '#ff4444',
                backgroundColor: 'rgba(255, 68, 68, 0.1)',
                yAxisID: 'y'
            }, {
                label: 'Humidity (%)',
                data: [],
                borderColor: '#2196f3',
                backgroundColor: 'rgba(33, 150, 243, 0.1)',
                yAxisID: 'y1'
            }, {
                label: 'Wind Speed (km/h)',
                data: [],
                borderColor: '#4caf50',
                backgroundColor: 'rgba(76, 175, 80, 0.1)',
                yAxisID: 'y'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    beginAtZero: true
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    beginAtZero: true,
                    max: 100,
                    grid: {
                        drawOnChartArea: false,
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Weather Conditions Over Time'
                }
            }
        }
    });
    
    // Load initial data
    updateChartsWithSimulationData();
}

function updateChartsWithSimulationData() {
    if (!window.simulationData || !fireMetricsChart) return;
    
    const timeLabels = [];
    const burnedAreaData = [];
    const intensityData = [];
    const spreadRateData = [];
    
    // Generate time-series data from simulation
    window.simulationData.fire_grids.forEach((grid, index) => {
        const timeStep = window.simulationData.time_step || 10;
        timeLabels.push(`${index * timeStep} min`);
        
        // Calculate burned area percentage
        const totalCells = grid.length * grid[0].length;
        const burnedCells = grid.flat().filter(cell => cell > 0.1).length;
        const burnedPercentage = (burnedCells / totalCells) * 100;
        burnedAreaData.push(burnedPercentage);
        
        // Calculate average intensity
        const avgIntensity = grid.flat().reduce((sum, val) => sum + val, 0) / totalCells * 100;
        intensityData.push(avgIntensity);
        
        // Estimate spread rate (simplified)
        const spreadRate = index > 0 ? (burnedPercentage - burnedAreaData[index - 1]) * 0.6 : 0;
        spreadRateData.push(Math.max(0, spreadRate));
    });
    
    // Update fire metrics chart
    fireMetricsChart.data.labels = timeLabels;
    fireMetricsChart.data.datasets[0].data = burnedAreaData;
    fireMetricsChart.data.datasets[1].data = intensityData;
    fireMetricsChart.data.datasets[2].data = spreadRateData;
    fireMetricsChart.update();
    
    // Generate weather data (simulated)
    const weatherLabels = timeLabels;
    const tempData = timeLabels.map((_, i) => 25 + Math.sin(i * 0.5) * 5 + Math.random() * 3);
    const humidityData = timeLabels.map((_, i) => Math.max(20, 60 - i * 2 + Math.random() * 10));
    const windData = timeLabels.map(() => 10 + Math.random() * 15);
    
    // Update weather chart
    if (weatherChart) {
        weatherChart.data.labels = weatherLabels;
        weatherChart.data.datasets[0].data = tempData;
        weatherChart.data.datasets[1].data = humidityData;
        weatherChart.data.datasets[2].data = windData;
        weatherChart.update();
    }
}

function destroyCharts() {
    if (fireMetricsChart) {
        fireMetricsChart.destroy();
        fireMetricsChart = null;
    }
    if (weatherChart) {
        weatherChart.destroy();
        weatherChart = null;
    }
}

// Event listeners for weather overlay checkboxes
document.addEventListener('DOMContentLoaded', function() {
    const weatherCheckboxes = ['windLayer', 'temperatureLayer', 'humidityLayer', 'precipitationLayer'];
    
    weatherCheckboxes.forEach(id => {
        const checkbox = document.getElementById(id);
        if (checkbox) {
            checkbox.addEventListener('change', function() {
                if (weatherOverlayActive) {
                    loadWeatherData();
                }
            });
        }
    });
});

// Update 3D visualization when time slider changes
function update3DVisualization() {
    if (terrain3DActive && window.simulationData) {
        add3DFireVisualization();
    }
}

// Update charts when time slider changes
function updateChartsCurrentTime() {
    if (chartsVisible && fireMetricsChart) {
        const currentStep = parseInt(document.getElementById('timeSlider').value);
        
        // Simple highlight by updating chart title
        const timeStep = window.simulationData ? window.simulationData.time_step || 10 : 10;
        const currentTime = currentStep * timeStep;
        
        fireMetricsChart.options.plugins.title.text = `Fire Progression Metrics (Current: ${currentTime} min)`;
        fireMetricsChart.update('none'); // Update without animation
        
        if (weatherChart) {
            weatherChart.options.plugins.title.text = `Weather Conditions Over Time (Current: ${currentTime} min)`;
            weatherChart.update('none');
        }
    }
}

// Export functions for global access
window.advancedViz = {
    toggleWeatherOverlay,
    toggle3DTerrain,
    toggleEvacuationRoutes,
    toggleCharts,
    update3DVisualization,
    updateChartsCurrentTime,
    updateChartsWithSimulationData,
    addEvacuationZone,
    calculateRoutes,
    clearEvacuationData
};
