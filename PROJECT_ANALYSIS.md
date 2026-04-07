# Wildfire Simulation Project - Comprehensive Analysis

## 📋 Project Overview

**Enhanced Wildfire Simulation Web App** is a comprehensive Flask-based web application for simulating and visualizing wildfire spread using advanced hybrid modeling techniques, real-time data integration, and interactive visualization.

- **Technology Stack**: Python 3.8+ (3.13), Flask, PyTorch, NumPy, Pandas, Leaflet.js
- **Architecture**: Modular, scalable, with clean separation of concerns
- **Purpose**: Predict fire behavior, analyze spread patterns, and support emergency planning

---

## 🏗️ Project Structure

### Root Level Files
- **`app.py`** - Main Flask application entry point with route definitions
- **`wildfire_sim.py`** - Legacy/standalone simulation script
- **`setup.py`** - Project installation and initialization script
- **`requirements.txt`** - Python dependencies (14 packages)
- **`requirements-minimal.txt`** - Minimal dependency set for lightweight deployments
- **README.md** - Project documentation

### Core Directories

#### 1. `src/` - Main Application Package
```
src/
├── __init__.py
├── data/                    # External data integration
│   ├── firms_client.py     # NASA FIRMS fire hotspot API client
│   └── weather_client.py   # OpenWeatherMap API client
├── models/                  # Machine learning and physics models
│   ├── ml_model.py         # Enhanced neural network for fire prediction
│   ├── ml_model_fallback.py # Fallback model (if PyTorch unavailable)
│   ├── ml_model_backup.py
│   ├── ml_model_clean.py
│   └── physics_model.py    # Rothermel fire behavior model
├── simulation/              # Core simulation engine
│   ├── __init__.py
│   └── engine.py           # WildfireSimulationEngine class
└── utils/                   # Utility modules
    ├── config.py           # Configuration management
    ├── logging_config.py   # Structured logging setup
    └── validators.py       # Input validation and error handling
```

#### 2. `data/` - Data Management
```
data/
├── input/
│   └── config.json         # Simulation configuration (API keys, parameters)
└── output/
    └── simulation_data.json # Generated simulation results
```

#### 3. `static/` - Frontend Assets
```
static/
├── css/
│   └── style.css          # Main stylesheet
└── js/
    ├── script.js          # Main UI logic
    └── advanced-viz.js    # Advanced visualization features
```

#### 4. `templates/` - Flask Templates
```
templates/
└── index.html             # Main web interface with Leaflet.js map
```

#### 5. `tests/` - Test Suite
```
tests/
├── __init__.py
└── test_config.py        # Configuration tests
```

#### 6. `logs/` - Application Logs
- Runtime logs from the simulation and API interactions

#### 7. `models/` - Trained Models
- Storage for serialized ML models

---

## 🔧 Key Components & Architecture

### 1. Data Integration Layer (`src/data/`)

#### FIRMSClient
- **Purpose**: Fetch real-world fire hotspot data from NASA FIRMS API
- **Features**:
  - Validates API keys
  - Fallback to mock data if API unavailable
  - Returns fire coordinates and brightness values
  - Supports configurable grid coordinate mapping

#### WeatherClient
- **Purpose**: Fetch current weather conditions from OpenWeatherMap
- **Features**:
  - Retrieves wind speed, humidity, temperature
  - Fallback default weather values
  - Area-specific weather for simulation bounding box

### 2. Physics Model (`src/models/physics_model.py`)

**Rothermel Fire Behavior Model Implementation**
- Calculates fire spread rates based on:
  - Fuel moisture
  - Wind speed and direction
  - Terrain slope (aspect and gradient)
  - Vegetation type and fuel loading
- Produces realistic fire behavior predictions
- Physics-based rather than purely empirical

### 3. ML Model (`src/models/ml_model.py`)

**Hybrid Fire Spread Prediction**
- **Dual Approach**:
  - Neural Network (PyTorch) for advanced predictions
  - Fallback model for environments without PyTorch
- **Architecture** (PyTorch version):
  - Input layer: 8 features (moisture, wind, slope, fuel, etc.)
  - Hidden layers: [64, 32, 16] neurons with ReLU activation
  - Dropout regularization (0.2 rate)
  - Output: Fire spread probability
- **Training**:
  - Synthetic data generation (5000+ samples)
  - 100 epochs with Adam optimizer
  - Binary cross-entropy loss function

### 4. Simulation Engine (`src/simulation/engine.py`)

**WildfireSimulationEngine Class**

Core Responsibilities:
1. **Initialize Components**
   - FIRMS client for fire data
   - Weather client for conditions
   - Physics model for behavior
   - ML model for predictions

2. **Generate Spatial Data**
   - Vegetation grids (fuel moisture, fuel types)
   - Fuel type zoning (grass, mixed, forest)
   - Spatial smoothing for realism

3. **Fire Simulation**
   - Time-stepped progression
   - Hybrid physics-ML predictions
   - Fire spread cell calculation
   - Brightness/intensity tracking

4. **Visualization Generation**
   - Fire grid heatmaps
   - Animated GIF sequences
   - JSON data for web interface

5. **Output Management**
   - Saves simulation data to JSON
   - Generates visualization artifacts

### 5. Configuration System (`src/utils/config.py`)

**Flexible Configuration Management**
- **Priority Chain**:
  1. Environment variables (highest)
  2. `.env` file via python-dotenv
  3. `data/input/config.json` (fallback)
  4. Default hardcoded values (lowest)

**Configuration Parameters**:
```
FIRMS_API_KEY          # NASA FIRMS API credential
OWM_API_KEY            # OpenWeatherMap API credential
GRID_SIZE              # Simulation grid dimensions (10-500, default: 100)
AREA_BBOX              # Geographic bounding box [min_lon, min_lat, max_lon, max_lat]
SIM_DURATION_MIN       # Total simulation time in minutes (default: 120)
TIME_STEP_MIN          # Timestep interval in minutes (default: 10)
IGNITION_POINTS        # Starting fire locations [[x1,y1], [x2,y2], ...]
FLASK_HOST/PORT        # Web server configuration
LOG_LEVEL/FILE         # Logging configuration
```

### 6. Validation System (`src/utils/validators.py`)

**Input Validation Functions**:
- `validate_api_key()` - Checks API credentials format
- `validate_grid_coordinates()` - Ensures coordinates within grid bounds
- `validate_simulation_request()` - Validates custom simulation requests
- `ValidationError` - Custom exception class

---

## 🌐 Flask Routes & API

### Main Routes

1. **`GET /`**
   - Serves main web interface (index.html)
   - Returns interactive Leaflet.js map

2. **`GET /simulation_data`**
   - Returns cached simulation data
   - Runs new simulation if cache doesn't exist
   - Returns JSON with:
     - Fire grids (time series)
     - Bounding box
     - Metadata

3. **`POST /run_new_simulation`**
   - Triggers new simulation run
   - Returns success status and data

4. **`POST /run_custom_simulation`**
   - Accepts custom ignition point from map click
   - Validates coordinates
   - Runs simulation with custom starting point
   - Returns updated fire data

5. **`POST /api/statistics`**
   - Returns fire statistics (coverage %, spread rate, etc.)

6. **`GET /api/health`** (implied)
   - Health check endpoint

---

## 🎨 Frontend Features

### Interactive Map (`templates/index.html` + `static/js/script.js`)

**Libraries**:
- **Leaflet.js** (v1.9.3) - Base mapping engine
- **Leaflet.Heat** - Heatmap visualization
- **Chart.js** - Time-series and analytics charts
- **Three.js** (v128) - 3D terrain visualization

**UI Controls**:
- ⏱️ Time slider for stepping through simulation
- ▶️ Play/Pause/Reset/New Simulation buttons
- 📍 Location selection mode (click-to-ignite)
- 🌤️ Weather overlay toggle
- 🏔️ 3D terrain view
- 🚨 Evacuation route planning
- 📊 Analytics charts

**Visualizations**:
- 🔥 Real-time fire spread heatmap
- 🌊 Fire intensity gradients
- 💨 Wind pattern overlays
- 🌡️ Temperature distribution
- 💧 Humidity levels
- 🛣️ Evacuation routes

---

## 📦 Dependencies

### Core Framework
- **flask** (2.3.0+) - Web framework

### Data Processing
- **numpy** (1.21.0+) - Numerical arrays
- **pandas** (1.5.0+) - Data structures
- **scipy** (1.10.0+) - Scientific computing (optional, for spatial smoothing)

### Machine Learning
- **torch** (1.13.0+) - PyTorch neural networks
- **scikit-learn** (1.1.0+) - ML utilities

### Visualization
- **matplotlib** (3.5.0+) - Static plots
- **imageio** (2.25.0+) - Image/GIF generation

### Utilities
- **requests** (2.28.0+) - HTTP client for APIs
- **python-dotenv** (0.19.0+) - Environment variable management
- **python-dateutil** (2.8.0+) - Date/time utilities

### Testing & Development
- **pytest** (7.0.0+) - Test framework

---

## 🔄 Data Flow

```
User Input (Map Click)
    ↓
Flask Route Handler
    ↓
Validation Layer
    ↓
Simulation Engine
    ├── Fetch Real Fire Data (FIRMS API)
    ├── Fetch Weather Data (OpenWeatherMap)
    ├── Generate Vegetation Grids
    ├── Initialize Fire Grid
    ├── Time-stepped Loop:
    │   ├── Physics Model Calculation
    │   ├── ML Model Prediction
    │   ├── Fire Spread Calculation
    │   └── Grid State Update
    ├── Generate Heatmap
    ├── Save Results (JSON + GIF)
    └── Return Visualization Data
    ↓
Flask JSON Response
    ↓
Frontend (Leaflet + Chart.js)
    ├── Render Heatmap
    ├── Update Time Series
    └── Display Analytics
```

---

## 🚀 Running the Application

### Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Configure API keys
# Edit data/input/config.json or create .env file

# Run the application
python app.py

# Access in browser
http://localhost:5000
```

### Configuration
Before running, set API keys in `data/input/config.json`:
1. **NASA FIRMS API** - https://firms.modaps.eosdis.nasa.gov/api/
2. **OpenWeatherMap API** - https://openweathermap.org/api

### Troubleshooting
- If PyTorch fails to install, fallback model will be used
- Missing API keys trigger mock data generation
- Check `logs/wildfire_simulation.log` for detailed error messages

---

## 🔬 Physics & ML Integration

### Hybrid Modeling Approach

The system combines two complementary approaches:

1. **Physics-Based (Rothermel Model)**
   - Deterministic calculations based on physical laws
   - Factors: wind, slope, fuel load, moisture
   - Predictable, interpretable

2. **Machine Learning (Neural Network)**
   - Pattern recognition from training data
   - Captures complex interactions
   - Non-linear relationships

**Integration**: 
- Both models run independently
- Results can be:
  - Averaged
  - Weighted by confidence
  - Used for uncertainty quantification

---

## 📊 Default Simulation Parameters

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| Grid Size | 100×100 | 10-500 | Simulation resolution |
| Duration | 120 min | ∞ | Total simulation time |
| Time Step | 10 min | ∞ | Calculation interval |
| Area | CA Region | Custom | [-120.5, 37.5, -119.5, 38.5] |
| Ignition | Center point | Custom | [50, 50] in grid coords |

---

## 🛡️ Error Handling & Fallbacks

The application is designed with graceful degradation:

1. **Missing API Keys**
   - → Uses mock fire/weather data
   - Simulation still runs with synthetic inputs

2. **API Connection Failure**
   - → Retries with exponential backoff
   - Falls back to cached/mock data

3. **PyTorch Not Available**
   - → Switches to simpler fallback model
   - Uses scikit-learn compatible approach

4. **Invalid Input**
   - → ValidationError with clear messages
   - Returns 400 HTTP status

5. **Simulation Errors**
   - → Logged and returned to frontend
   - Returns 500 with error details

---

## 🔮 Future Enhancement Opportunities

1. **Database Integration**
   - Store historical simulations
   - User accounts for simulation management

2. **Real-time Updates**
   - WebSocket for live simulation progress
   - Streaming results during computation

3. **Model Improvement**
   - More sophisticated neural network architectures
   - Transfer learning from real fire data
   - Ensemble methods

4. **Advanced Visualizations**
   - Satellite imagery overlays
   - Real-time CAM/Grad-CAM for ML explainability
   - VR/AR interfaces

5. **Optimization**
   - Parallel computation with GPU support
   - Caching strategies
   - Multi-area simulation

6. **Deployment**
   - Docker containerization
   - Cloud deployment (AWS, GCP, Azure)
   - Distributed computing

---

## 📝 Summary

This is a sophisticated wildfire simulation platform that:
- ✅ Integrates real-world fire data and weather
- ✅ Combines physics and ML for accurate predictions
- ✅ Provides interactive visualization interface
- ✅ Handles errors gracefully with fallbacks
- ✅ Supports custom simulation parameters
- ✅ Offers analytics and planning tools

**Ideal for**: Fire management agencies, emergency planning, research, education, and community preparedness.
