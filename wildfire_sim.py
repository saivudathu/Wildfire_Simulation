import requests
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import imageio
import json
import os
import matplotlib.pyplot as plt
import logging
from typing import Tuple, List, Optional
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration (loaded from config.json)
def load_config() -> dict:
    """Load configuration with error handling."""
    config_path = Path('data/input/config.json')
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        logger.info("Configuration loaded successfully")
        return config
    except FileNotFoundError:
        logger.error(f"Configuration file not found: {config_path}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in configuration file: {e}")
        raise

def validate_config(config: dict) -> dict:
    """Validate configuration parameters."""
    required_keys = ['FIRMS_API_KEY', 'OWM_API_KEY', 'GRID_SIZE', 'AREA_BBOX', 
                     'SIM_DURATION_MIN', 'TIME_STEP_MIN', 'IGNITION_POINTS']
    
    for key in required_keys:
        if key not in config:
            raise ValueError(f"Missing required configuration key: {key}")
    
    # Validate types and ranges
    if not isinstance(config['GRID_SIZE'], int) or config['GRID_SIZE'] < 10 or config['GRID_SIZE'] > 500:
        raise ValueError("GRID_SIZE must be an integer between 10 and 500")
    
    if not isinstance(config['AREA_BBOX'], list) or len(config['AREA_BBOX']) != 4:
        raise ValueError("AREA_BBOX must be a list of 4 coordinates [min_lon, min_lat, max_lon, max_lat]")
    
    if config['AREA_BBOX'][0] >= config['AREA_BBOX'][2] or config['AREA_BBOX'][1] >= config['AREA_BBOX'][3]:
        raise ValueError("Invalid AREA_BBOX: min coordinates must be less than max coordinates")
    
    if not isinstance(config['SIM_DURATION_MIN'], int) or config['SIM_DURATION_MIN'] <= 0:
        raise ValueError("SIM_DURATION_MIN must be a positive integer")
    
    if not isinstance(config['TIME_STEP_MIN'], int) or config['TIME_STEP_MIN'] <= 0:
        raise ValueError("TIME_STEP_MIN must be a positive integer")
    
    if not isinstance(config['IGNITION_POINTS'], list):
        raise ValueError("IGNITION_POINTS must be a list of coordinate pairs")
    
    for point in config['IGNITION_POINTS']:
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError("Each ignition point must be a list of 2 coordinates [x, y]")
        if not (0 <= point[0] < config['GRID_SIZE'] and 0 <= point[1] < config['GRID_SIZE']):
            raise ValueError(f"Ignition point {point} is outside grid bounds (0, 0) to ({config['GRID_SIZE']}, {config['GRID_SIZE']})")
    
    logger.info("Configuration validation passed")
    return config

config = validate_config(load_config())
FIRMS_API_KEY = config['FIRMS_API_KEY']
OWM_API_KEY = config['OWM_API_KEY']
GRID_SIZE = config['GRID_SIZE']
AREA_BBOX = config['AREA_BBOX']
SIM_DURATION_MIN = config['SIM_DURATION_MIN']
TIME_STEP_MIN = config['TIME_STEP_MIN']
IGNITION_POINTS = config['IGNITION_POINTS']

# Data Fetching Functions
def fetch_firms_data() -> np.ndarray:
    """Fetch recent fire hotspots from NASA FIRMS (last 24h)."""
    if FIRMS_API_KEY == "YOUR_NASA_FIRMS_KEY":
        logger.warning("Using mock FIRMS data - API key not configured")
        return generate_mock_fire_data()
    
    url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{FIRMS_API_KEY}/MODIS/{AREA_BBOX[0]},{AREA_BBOX[1]},{AREA_BBOX[2]},{AREA_BBOX[3]}/1"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        if not response.text.strip():
            logger.warning("Empty response from FIRMS API")
            return np.array([])
            
        df = pd.read_csv(pd.StringIO(response.text))
        if df.empty:
            logger.info("No fire data available from FIRMS")
            return np.array([])
            
        df['x'] = ((df['longitude'] - AREA_BBOX[0]) / (AREA_BBOX[2] - AREA_BBOX[0])) * GRID_SIZE
        df['y'] = ((df['latitude'] - AREA_BBOX[1]) / (AREA_BBOX[3] - AREA_BBOX[1])) * GRID_SIZE
        
        logger.info(f"Fetched {len(df)} fire hotspots from FIRMS")
        return df[['x', 'y', 'brightness']].values
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching FIRMS data: {e}")
        return generate_mock_fire_data()
    except Exception as e:
        logger.error(f"Unexpected error processing FIRMS data: {e}")
        return np.array([])

def generate_mock_fire_data() -> np.ndarray:
    """Generate mock fire data for testing when API is unavailable."""
    logger.info("Generating mock fire data")
    np.random.seed(42)  # For reproducible results
    n_fires = np.random.randint(3, 8)
    mock_data = []
    for _ in range(n_fires):
        x = np.random.uniform(10, GRID_SIZE - 10)
        y = np.random.uniform(10, GRID_SIZE - 10)
        brightness = np.random.uniform(300, 400)
        mock_data.append([x, y, brightness])
    return np.array(mock_data)

def fetch_weather_data() -> Tuple[float, float, float]:
    """Fetch current weather from OpenWeatherMap."""
    if OWM_API_KEY == "YOUR_OPENWEATHERMAP_KEY":
        logger.warning("Using default weather data - API key not configured")
        return 5.0, 0.5, 25.0
    
    lat = (AREA_BBOX[1] + AREA_BBOX[3]) / 2
    lon = (AREA_BBOX[0] + AREA_BBOX[2]) / 2
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OWM_API_KEY}&units=metric"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        wind_speed = data.get('wind', {}).get('speed', 5.0)
        humidity = data.get('main', {}).get('humidity', 50) / 100
        temp = data.get('main', {}).get('temp', 25.0)
        
        logger.info(f"Weather data: wind={wind_speed}m/s, humidity={humidity*100}%, temp={temp}°C")
        return wind_speed, humidity, temp
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching weather data: {e}")
        return 5.0, 0.5, 25.0  # Defaults
    except Exception as e:
        logger.error(f"Unexpected error processing weather data: {e}")
        return 5.0, 0.5, 25.0

def generate_vegetation_grid():
    """Mock vegetation/fuel data (replace with Copernicus API)."""
    fuel_moisture = np.random.uniform(0.05, 0.3, (GRID_SIZE, GRID_SIZE))
    fuel_type = np.random.randint(1, 11, (GRID_SIZE, GRID_SIZE))
    return fuel_moisture, fuel_type

# Hybrid Models
def rothermel_spread_rate(fuel_moisture, wind_speed, slope=0):
    """Physics-based: Simplified Rothermel rate of spread (m/min)."""
    return (1 + wind_speed * 0.3) / (1 + fuel_moisture * 5) * (1 + np.tan(slope))

class FireProbNN(nn.Module):
    """ML: Simple NN for probabilistic adjustment."""
    def __init__(self):
        super().__init__()
        self.fc1 = nn.Linear(4, 16)
        self.fc2 = nn.Linear(16, 1)
    
    def forward(self, x):
        x = torch.relu(self.fc1(x))
        return torch.sigmoid(self.fc2(x))

def train_ml_model(model, data):
    """Train on mock/historical data."""
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.MSELoss()
    for _ in range(100):
        inputs = torch.tensor(data[:, :4], dtype=torch.float32)
        labels = torch.tensor(data[:, 4:], dtype=torch.float32)
        preds = model(inputs)
        loss = loss_fn(preds, labels)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

# Severity Analysis Functions
def calculate_fire_severity(fire_grid, wind_speed, humidity, fuel_moisture):
    """Calculate fire severity metrics for the simulation."""
    total_cells = fire_grid.size
    active_fire_cells = np.sum(fire_grid > 0)
    burned_percentage = (active_fire_cells / total_cells) * 100
    
    # Calculate average fire intensity
    avg_intensity = np.mean(fire_grid[fire_grid > 0]) if active_fire_cells > 0 else 0
    
    # Calculate spread rate based on conditions
    avg_spread_rate = rothermel_spread_rate(np.mean(fuel_moisture) * humidity, wind_speed)
    
    # Determine severity level
    if burned_percentage < 5:
        severity_level = "Low"
    elif burned_percentage < 15:
        severity_level = "Moderate"
    elif burned_percentage < 30:
        severity_level = "High"
    else:
        severity_level = "Extreme"
    
    return {
        'burned_percentage': burned_percentage,
        'active_fire_cells': int(active_fire_cells),
        'avg_intensity': float(avg_intensity),
        'avg_spread_rate': float(avg_spread_rate),
        'severity_level': severity_level,
        'total_cells': int(total_cells)
    }

def calculate_spread_range(fire_grids, grid_size, bbox):
    """Calculate the maximum spread range from ignition points."""
    if not fire_grids:
        return 0, []
    
    # Find initial fire locations (first timestep)
    initial_fires = np.where(np.array(fire_grids[0]) > 0)
    if len(initial_fires[0]) == 0:
        return 0, []
    
    # Find final fire extent
    final_fires = np.where(np.array(fire_grids[-1]) > 0)
    if len(final_fires[0]) == 0:
        return 0, []
    
    # Calculate maximum distance from any initial fire point to any final fire point
    max_distance = 0
    spread_zones = []
    
    # Convert grid coordinates to real-world distances (approximate)
    lat_range = bbox[3] - bbox[1]  # degrees
    lon_range = bbox[2] - bbox[0]  # degrees
    
    # Approximate conversion (1 degree ≈ 111 km)
    km_per_grid_lat = (lat_range / grid_size) * 111
    km_per_grid_lon = (lon_range / grid_size) * 111 * np.cos(np.radians((bbox[1] + bbox[3]) / 2))
    
    for init_i, init_j in zip(initial_fires[0], initial_fires[1]):
        distances = []
        for final_i, final_j in zip(final_fires[0], final_fires[1]):
            # Calculate distance in km
            dist_lat = (final_i - init_i) * km_per_grid_lat
            dist_lon = (final_j - init_j) * km_per_grid_lon
            distance = np.sqrt(dist_lat**2 + dist_lon**2)
            distances.append(distance)
            max_distance = max(max_distance, distance)
        
        # Create spread zone for this ignition point
        if distances:
            spread_zones.append({
                'ignition_point': [int(init_i), int(init_j)],
                'max_spread_km': float(max(distances)),
                'avg_spread_km': float(np.mean(distances))
            })
    
    return float(max_distance), spread_zones

# Main Simulation
def run_simulation(custom_ignition_points=None):
    # Fetch Data
    fire_data = fetch_firms_data()
    wind_speed, humidity, temp = fetch_weather_data()
    fuel_moisture, fuel_type = generate_vegetation_grid()
    
    # Initialize Fire Grid
    fire_grid = np.zeros((GRID_SIZE, GRID_SIZE))
    for x, y, intensity in fire_data:
        ix, iy = int(x), int(y)
        if 0 <= ix < GRID_SIZE and 0 <= iy < GRID_SIZE:
            fire_grid[iy, ix] = intensity / 500
    
    # Use custom ignition points if provided, otherwise use config defaults
    ignition_points = custom_ignition_points if custom_ignition_points is not None else IGNITION_POINTS
    for ix, iy in ignition_points:
        fire_grid[iy, ix] = 1.0
    
    # ML Model
    model = FireProbNN()
    mock_data = np.random.rand(1000, 5)
    mock_data[:, 0] = fuel_moisture.flatten()[:1000]
    mock_data[:, 1] = wind_speed
    mock_data[:, 2] = temp
    mock_data[:, 3] = fuel_type.flatten()[:1000]
    mock_data[:, 4] = np.random.rand(1000)
    train_ml_model(model, mock_data)
    
    # Optimized Simulation Loop with vectorized operations
    fire_grids = []
    logger.info(f"Starting simulation: {SIM_DURATION_MIN} minutes, {TIME_STEP_MIN} minute steps")
    
    for t in range(0, SIM_DURATION_MIN, TIME_STEP_MIN):
        step_num = t // TIME_STEP_MIN
        logger.info(f"Processing time step {step_num + 1}/{SIM_DURATION_MIN // TIME_STEP_MIN}")
        
        # Find active fire cells
        fire_mask = fire_grid > 0
        active_cells = np.where(fire_mask)
        
        if len(active_cells[0]) == 0:
            logger.info("No active fires remaining")
            break
            
        new_fire_grid = fire_grid.copy()
        
        # Vectorized processing of active fire cells
        for idx in range(len(active_cells[0])):
            i, j = active_cells[0][idx], active_cells[1][idx]
            
            local_moisture = fuel_moisture[i, j] * humidity
            rate = rothermel_spread_rate(local_moisture, wind_speed)
            
            # Batch process ML model for efficiency
            inputs = torch.tensor([[local_moisture, wind_speed, temp, fuel_type[i, j]]], dtype=torch.float32)
            prob = model(inputs).item()
            
            # Define neighbor offsets
            neighbors = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
            
            for di, dj in neighbors:
                ni, nj = i + di, j + dj
                if (0 <= ni < GRID_SIZE and 0 <= nj < GRID_SIZE and 
                    np.random.rand() < prob * rate / 10):
                    spread_intensity = fire_grid[i, j] * 0.8
                    new_fire_grid[ni, nj] = max(new_fire_grid[ni, nj], spread_intensity)
        
        # Apply fire decay over time
        fire_grid = new_fire_grid * 0.95  # Slight decay to prevent infinite burning
        fire_grids.append(fire_grid.tolist())
    
    # Save GIF
    frames = []
    for t, grid in enumerate(fire_grids):
        plt.figure()
        plt.imshow(grid, cmap='hot', vmin=0, vmax=1)
        plt.title(f"Time: {t * TIME_STEP_MIN} min")
        plt.colorbar(label='Fire Intensity')
        frame_path = f"data/output/frame_{t}.png"
        plt.savefig(frame_path)
        plt.close()
        frames.append(frame_path)
    
    with imageio.get_writer('data/output/wildfire_spread.gif', mode='I') as writer:
        for frame in frames:
            image = imageio.imread(frame)
            writer.append_data(image)
            os.remove(frame)
    
    # Calculate severity analysis and spread range
    final_grid = np.array(fire_grids[-1]) if fire_grids else np.zeros((GRID_SIZE, GRID_SIZE))
    severity_analysis = calculate_fire_severity(final_grid, wind_speed, humidity, fuel_moisture)
    max_spread_range, spread_zones = calculate_spread_range(fire_grids, GRID_SIZE, AREA_BBOX)
    
    # Save simulation data
    output_data = {
        'grids': fire_grids, 
        'bbox': AREA_BBOX, 
        'grid_size': GRID_SIZE,
        'time_step': TIME_STEP_MIN,
        'wind_speed': wind_speed,
        'humidity': humidity,
        'temperature': temp,
        'severity_analysis': severity_analysis,
        'max_spread_range_km': max_spread_range,
        'spread_zones': spread_zones,
        'ignition_points': ignition_points
    }
    
    os.makedirs('data/output', exist_ok=True)
    with open('data/output/simulation_data.json', 'w') as f:
        json.dump(output_data, f, indent=2)
    
    # Risk Assessment
    burned_area = np.sum(np.array(fire_grids[-1]) > 0) / (GRID_SIZE ** 2) * 100
    print(f"Burned Area: {burned_area:.2f}%")
    
    return fire_grids, AREA_BBOX, GRID_SIZE

if __name__ == "__main__":
    run_simulation()
