from flask import Flask, render_template, jsonify, request
import json
import os
import logging
from pathlib import Path

# Import new modular components
from src.simulation.engine import WildfireSimulationEngine
from src.utils.config import config
from src.utils.logging_config import setup_logging
from src.utils.validators import validate_simulation_request, ValidationError

# Setup enhanced logging
setup_logging(
    log_level=config.get('LOG_LEVEL', 'INFO'),
    log_file=config.get('LOG_FILE'),
    console_output=True
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Initialize simulation engine
simulation_engine = WildfireSimulationEngine()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/simulation_data')
def simulation_data():
    try:
        # Check if cached simulation data exists
        data_file = Path('data/output/simulation_data.json')
        
        if data_file.exists():
            logger.info("Loading cached simulation data")
            with open(data_file, 'r') as f:
                data = json.load(f)
            return jsonify(data)
        else:
            logger.info("Running new simulation")
            # Run simulation using new engine
            fire_grids, bbox, grid_size = simulation_engine.run_simulation()
            
            # Load the saved data which includes additional metadata
            with open(data_file, 'r') as f:
                data = json.load(f)
            return jsonify(data)
            
    except Exception as e:
        logger.error(f"Error in simulation_data endpoint: {e}")
        return jsonify({
            'error': str(e),
            'grids': [],
            'bbox': [-120.5, 37.5, -119.5, 38.5],
            'grid_size': 100
        }), 500

@app.route('/run_new_simulation', methods=['POST'])
def run_new_simulation():
    """Endpoint to trigger a new simulation run."""
    try:
        logger.info("Starting new simulation run")
        fire_grids, bbox, grid_size = simulation_engine.run_simulation()
        
        # Load the complete data
        data_file = Path('data/output/simulation_data.json')
        with open(data_file, 'r') as f:
            data = json.load(f)
        
        return jsonify({
            'success': True,
            'message': 'New simulation completed successfully',
            'data': data
        })
    except Exception as e:
        logger.error(f"Error running new simulation: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/run_custom_simulation', methods=['POST'])
def run_custom_simulation():
    """Endpoint to run simulation with custom ignition point from map click."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        # Validate request data
        try:
            logger.info(f"Received custom simulation request data: {data}")
            validated_data = validate_simulation_request(data)
            lat = validated_data['lat']
            lng = validated_data['lng']
        except ValidationError as e:
            logger.error(f"Validation error in custom simulation: {e}")
            logger.error(f"Request data was: {data}")
            return jsonify({
                'success': False,
                'error': str(e)
            }), 400
        
        logger.info(f"Running custom simulation for location: {lat}, {lng}")
        
        # Get configuration
        bbox = config.area_bbox
        grid_size = config.grid_size
        
        # Convert lat/lng to grid coordinates
        grid_x = int(((lng - bbox[0]) / (bbox[2] - bbox[0])) * grid_size)
        grid_y = int(((lat - bbox[1]) / (bbox[3] - bbox[1])) * grid_size)
        
        logger.info(f"Coordinate conversion: lat={lat}, lng={lng} -> grid_x={grid_x}, grid_y={grid_y}")
        logger.info(f"Bbox: {bbox}, Grid size: {grid_size}")
        
        # Clamp coordinates to valid bounds instead of rejecting
        grid_x = max(0, min(grid_x, grid_size - 1))
        grid_y = max(0, min(grid_y, grid_size - 1))
        
        logger.info(f"Clamped coordinates: grid_x={grid_x}, grid_y={grid_y}")
        
        # Check if coordinates were outside bounds and warn user
        if (grid_x == 0 or grid_x == grid_size - 1 or grid_y == 0 or grid_y == grid_size - 1):
            logger.warning(f"Coordinates were near or outside bounds, clamped to ({grid_x}, {grid_y})")
        
        # Run simulation with custom ignition point
        custom_ignition_points = [[grid_x, grid_y]]
        fire_grids, bbox_result, grid_size_result = simulation_engine.run_simulation(custom_ignition_points)
        
        # Load the complete data
        data_file = Path('data/output/simulation_data.json')
        with open(data_file, 'r') as f:
            simulation_data = json.load(f)
        
        return jsonify({
            'success': True,
            'message': f'Custom simulation completed for location ({lat:.4f}, {lng:.4f})',
            'data': simulation_data,
            'selected_location': {
                'lat': lat,
                'lng': lng,
                'grid_x': grid_x,
                'grid_y': grid_y
            }
        })
        
    except Exception as e:
        logger.error(f"Error running custom simulation: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(ValidationError)
def handle_validation_error(error):
    return jsonify({'error': f'Validation error: {str(error)}'}), 400

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint."""
    try:
        return jsonify({
            'status': 'healthy',
            'timestamp': config.get('timestamp', 'unknown'),
            'version': '2.0.0',
            'services': {
                'simulation_engine': 'operational',
                'database': 'not_configured',
                'external_apis': 'configured'
            }
        })
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

@app.route('/api/config')
def get_config():
    """Get current configuration."""
    try:
        return jsonify({
            'grid_size': config.get('GRID_SIZE', 100),
            'simulation_duration': config.get('SIM_DURATION_MIN', 120),
            'time_step': config.get('TIME_STEP_MIN', 10),
            'bbox': config.get('AREA_BBOX', [-120.5, 37.5, -119.5, 38.5])
        })
    except Exception as e:
        logger.error(f"Error getting config: {e}")
        return jsonify({'error': 'Failed to get configuration'}), 500

@app.route('/api/weather', methods=['POST'])
def get_weather_data():
    """Get weather data for overlay visualization."""
    try:
        data = request.get_json()
        lat = data.get('lat', 37.7749)
        lng = data.get('lng', -122.4194)
        bounds = data.get('bounds', {})
        
        # Get weather data from weather client (returns tuple: wind_speed, humidity, temperature)
        wind_speed, humidity, temperature = simulation_engine.weather_client.fetch_current_weather()
        
        # Format for overlay visualization
        weather_overlay = {
            'wind': {
                'speed': wind_speed * 3.6,  # Convert m/s to km/h
                'direction': 180 + (hash(str(lat + lng)) % 180),  # Simulated direction
                'bounds': bounds
            },
            'temperature': {
                'value': temperature,
                'bounds': bounds
            },
            'humidity': {
                'value': humidity * 100,  # Convert fraction to percentage
                'bounds': bounds
            },
            'precipitation': {
                'value': 0,  # Default no precipitation
                'bounds': bounds
            }
        }
        
        return jsonify(weather_overlay)
        
    except Exception as e:
        logger.error(f"Error getting weather data: {e}")
        return jsonify({'error': 'Failed to get weather data'}), 500

@app.route('/api/terrain', methods=['POST'])
def get_terrain_data():
    """Get terrain elevation data for 3D visualization."""
    try:
        data = request.get_json()
        bounds = data.get('bounds', {})
        resolution = data.get('resolution', 64)
        
        # Generate terrain data (in a real implementation, this would come from a DEM service)
        import numpy as np
        
        terrain_data = []
        lat_range = np.linspace(bounds.get('south', 37.7), bounds.get('north', 37.8), resolution)
        lng_range = np.linspace(bounds.get('west', -122.5), bounds.get('east', -122.4), resolution)
        
        for lat in lat_range:
            row = []
            for lng in lng_range:
                # Simple terrain generation (replace with real elevation data)
                elevation = abs(np.sin(lat * 100) * np.cos(lng * 100)) * 500 + np.random.normal(0, 50)
                row.append(max(0, elevation))
            terrain_data.append(row)
        
        return jsonify({
            'elevations': terrain_data,
            'bounds': bounds,
            'resolution': resolution
        })
        
    except Exception as e:
        logger.error(f"Error getting terrain data: {e}")
        return jsonify({'error': 'Failed to get terrain data'}), 500

@app.route('/api/evacuation/routes', methods=['POST'])
def calculate_evacuation_routes():
    """Calculate evacuation routes from danger zones to safe areas."""
    try:
        data = request.get_json()
        evacuation_zones = data.get('zones', [])
        
        # Define safe zones (in a real implementation, this would come from a database)
        safe_zones = [
            {'lat': 37.7849, 'lng': -122.4094, 'name': 'General Hospital', 'capacity': 500},
            {'lat': 37.7649, 'lng': -122.4394, 'name': 'Fire Station 1', 'capacity': 200},
            {'lat': 37.7949, 'lng': -122.3894, 'name': 'Community Center', 'capacity': 1000},
            {'lat': 37.7549, 'lng': -122.4194, 'name': 'Emergency Shelter', 'capacity': 800}
        ]
        
        routes = []
        for zone in evacuation_zones:
            zone_lat = zone.get('lat')
            zone_lng = zone.get('lng')
            
            # Find nearest safe zones
            for safe_zone in safe_zones:
                # Simple distance calculation (in a real implementation, use routing service)
                distance = ((zone_lat - safe_zone['lat'])**2 + (zone_lng - safe_zone['lng'])**2)**0.5
                
                routes.append({
                    'from': {'lat': zone_lat, 'lng': zone_lng},
                    'to': {'lat': safe_zone['lat'], 'lng': safe_zone['lng']},
                    'distance_km': distance * 111,  # Rough conversion to km
                    'estimated_time_min': distance * 111 * 2,  # Rough estimate
                    'safe_zone_name': safe_zone['name'],
                    'capacity': safe_zone['capacity']
                })
        
        return jsonify({
            'routes': routes,
            'safe_zones': safe_zones,
            'total_capacity': sum(zone['capacity'] for zone in safe_zones)
        })
        
    except Exception as e:
        logger.error(f"Error calculating evacuation routes: {e}")
        return jsonify({'error': 'Failed to calculate evacuation routes'}), 500

@app.route('/api/statistics')
def get_statistics():
    """Get comprehensive simulation statistics."""
    try:
        stats = simulation_engine.get_simulation_statistics()
        return jsonify({
            'success': True,
            'statistics': stats
        })
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    # Ensure output directory exists
    os.makedirs('data/output', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    logger.info("Starting Enhanced Wildfire Simulation Web App")
    
    # Use configuration for Flask settings
    app.run(
        debug=config.get('FLASK_DEBUG', True),
        host=config.get('FLASK_HOST', '0.0.0.0'),
        port=config.get('FLASK_PORT', 5000)
    )
