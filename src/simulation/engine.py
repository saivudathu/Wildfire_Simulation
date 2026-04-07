"""Enhanced wildfire simulation engine with modular architecture."""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for web server
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.colors import LinearSegmentedColormap
import imageio
import json
import os
import logging
from typing import List, Tuple, Dict, Any, Optional
from pathlib import Path

from ..data.firms_client import FIRMSClient
from ..data.weather_client import WeatherClient
from ..models.physics_model import FireBehaviorModel
from ..models.ml_model import FireSpreadPredictor
from ..utils.config import config
from ..utils.validators import validate_grid_coordinates, ValidationError

logger = logging.getLogger(__name__)

# Try to import scipy for spatial smoothing, fallback if not available
try:
    from scipy import ndimage
    SCIPY_AVAILABLE = True
except ImportError:
    logger.warning("Scipy not available, will use simple smoothing fallback")
    SCIPY_AVAILABLE = False

class WildfireSimulationEngine:
    """Enhanced wildfire simulation engine with hybrid modeling."""
    
    def __init__(self):
        """Initialize the simulation engine."""
        self.firms_client = FIRMSClient()
        self.weather_client = WeatherClient()
        self.physics_model = FireBehaviorModel()
        self.ml_model = FireSpreadPredictor()
        
        # Simulation parameters
        self.grid_size = config.grid_size
        self.bbox = config.area_bbox
        self.sim_duration = config.sim_duration_min
        self.time_step = config.time_step_min
        
        # Initialize ML model if not trained
        self._ensure_ml_model_trained()
        
        logger.info("Wildfire simulation engine initialized")
    
    def _ensure_ml_model_trained(self):
        """Ensure ML model is trained with synthetic data."""
        try:
            # Check if model exists and is trained
            if not hasattr(self.ml_model, 'model') or self.ml_model.model is None:
                logger.info("Training ML model with synthetic data...")
                features, labels = self.ml_model.generate_training_data(5000)
                self.ml_model.train(features, labels, epochs=100)
                logger.info("ML model training completed")
        except Exception as e:
            logger.error(f"Error training ML model: {e}")
    
    def generate_vegetation_grid(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate vegetation and fuel data grids.
        
        Returns:
            Tuple of (fuel_moisture, fuel_type) grids
        """
        # Generate more realistic fuel patterns
        np.random.seed(42)
        
        # Create base fuel moisture with spatial correlation
        fuel_moisture = np.random.uniform(0.05, 0.3, (self.grid_size, self.grid_size))
        
        # Add spatial smoothing for realism
        if SCIPY_AVAILABLE:
            fuel_moisture = ndimage.gaussian_filter(fuel_moisture, sigma=2.0)
        else:
            # Simple smoothing fallback using manual convolution
            kernel = np.ones((3, 3)) / 9.0
            padded = np.pad(fuel_moisture, 1, mode='edge')
            smoothed = np.zeros_like(fuel_moisture)
            for i in range(fuel_moisture.shape[0]):
                for j in range(fuel_moisture.shape[1]):
                    smoothed[i, j] = np.sum(padded[i:i+3, j:j+3] * kernel)
            fuel_moisture = smoothed
        
        # Generate fuel types with spatial clustering
        fuel_type = np.random.randint(1, 11, (self.grid_size, self.grid_size))
        
        # Create fuel type zones (simplified)
        center_x, center_y = self.grid_size // 2, self.grid_size // 2
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                distance = np.sqrt((i - center_x)**2 + (j - center_y)**2)
                if distance < self.grid_size * 0.2:
                    fuel_type[i, j] = 1  # Grass in center
                elif distance < self.grid_size * 0.4:
                    fuel_type[i, j] = np.random.choice([2, 3, 4])  # Mixed vegetation
                else:
                    fuel_type[i, j] = np.random.choice([5, 6, 7, 8])  # Forest/brush
        
        return fuel_moisture, fuel_type
    
    def initialize_fire_grid(self, custom_ignition_points: Optional[List[List[int]]] = None) -> np.ndarray:
        """
        Initialize fire grid with ignition points and real fire data.
        
        Args:
            custom_ignition_points: Custom ignition points to use
            
        Returns:
            Initial fire grid
        """
        fire_grid = np.zeros((self.grid_size, self.grid_size))
        
        # Add real fire data from FIRMS
        try:
            fire_data = self.firms_client.fetch_fire_data()
            for x, y, intensity in fire_data:
                ix, iy = int(x), int(y)
                if 0 <= ix < self.grid_size and 0 <= iy < self.grid_size:
                    fire_grid[iy, ix] = min(intensity / 500, 1.0)
            
            if len(fire_data) > 0:
                logger.info(f"Added {len(fire_data)} real fire hotspots to simulation")
        except Exception as e:
            logger.error(f"Error adding real fire data: {e}")
        
        # Add ignition points
        ignition_points = custom_ignition_points if custom_ignition_points is not None else config.ignition_points
        
        for point in ignition_points:
            try:
                ix, iy = validate_grid_coordinates(point[0], point[1], self.grid_size)
                fire_grid[iy, ix] = 1.0
                logger.info(f"Added ignition point at ({ix}, {iy})")
            except ValidationError as e:
                logger.warning(f"Invalid ignition point {point}: {e}")
        
        return fire_grid
    
    def run_simulation(self, custom_ignition_points: Optional[List[List[int]]] = None) -> Tuple[List[List[List[float]]], List[float], int]:
        """
        Run the complete wildfire simulation.
        
        Args:
            custom_ignition_points: Custom ignition points to use
            
        Returns:
            Tuple of (fire_grids, bbox, grid_size)
        """
        logger.info("Starting wildfire simulation")
        
        try:
            # Fetch environmental data
            wind_speed, humidity, temperature = self.weather_client.fetch_current_weather()
            fuel_moisture, fuel_type = self.generate_vegetation_grid()
            
            # Initialize fire grid
            fire_grid = self.initialize_fire_grid(custom_ignition_points)
            
            # Simulation loop
            fire_grids = []
            total_steps = self.sim_duration // self.time_step
            
            logger.info(f"Running simulation: {self.sim_duration} minutes, {self.time_step} minute steps ({total_steps} steps)")
            
            for step in range(total_steps):
                logger.info(f"Processing step {step + 1}/{total_steps}")
                
                # Store current grid state
                fire_grids.append(fire_grid.tolist())
                
                # Check for active fires
                active_cells = np.where(fire_grid > 0)
                if len(active_cells[0]) == 0:
                    logger.info("No active fires remaining, ending simulation")
                    break
                
                # Calculate new fire spread
                new_fire_grid = self._calculate_fire_spread(
                    fire_grid, fuel_moisture, fuel_type, wind_speed, humidity, temperature
                )
                
                # Apply fire decay
                fire_grid = new_fire_grid * 0.95  # Slight decay over time
                
                # Progress reporting
                if step % 5 == 0:
                    active_fires = np.sum(fire_grid > 0)
                    logger.info(f"Step {step}: {active_fires} active fire cells")
            
            # Save simulation results
            self._save_simulation_results(fire_grids, wind_speed, humidity, temperature, custom_ignition_points)
            
            # Generate visualization
            self._create_simulation_gif(fire_grids)
            
            logger.info(f"Simulation completed with {len(fire_grids)} time steps")
            return fire_grids, self.bbox, self.grid_size
            
        except Exception as e:
            logger.error(f"Error in simulation: {e}")
            raise
    
    def _calculate_fire_spread(self, 
                              fire_grid: np.ndarray,
                              fuel_moisture: np.ndarray,
                              fuel_type: np.ndarray,
                              wind_speed: float,
                              humidity: float,
                              temperature: float) -> np.ndarray:
        """
        Calculate fire spread for one time step using hybrid model.
        
        Args:
            fire_grid: Current fire intensity grid
            fuel_moisture: Fuel moisture grid
            fuel_type: Fuel type grid
            wind_speed: Wind speed in m/s
            humidity: Relative humidity (0-1)
            temperature: Temperature in Celsius
            
        Returns:
            Updated fire grid
        """
        new_fire_grid = fire_grid.copy()
        active_cells = np.where(fire_grid > 0)
        
        if len(active_cells[0]) == 0:
            return new_fire_grid
        
        # Prepare ML features for batch prediction
        features_list = []
        cell_positions = []
        
        for idx in range(len(active_cells[0])):
            i, j = active_cells[0][idx], active_cells[1][idx]
            
            local_moisture = fuel_moisture[i, j] * humidity
            local_fuel_type = fuel_type[i, j]
            
            # Create feature vector for ML model
            features = [
                local_moisture,      # fuel_moisture
                wind_speed,          # wind_speed
                temperature,         # temperature
                local_fuel_type,     # fuel_type
                humidity,            # humidity
                0.0,                 # slope (simplified)
                100.0,               # elevation (simplified)
                fire_grid[i, j]      # previous_fire_intensity
            ]
            
            features_list.append(features)
            cell_positions.append((i, j))
        
        # Batch ML prediction
        if features_list:
            features_array = np.array(features_list)
            ml_probabilities = self.ml_model.predict(features_array)
        else:
            ml_probabilities = []
        
        # Process each active fire cell
        for idx, (i, j) in enumerate(cell_positions):
            local_moisture = fuel_moisture[i, j] * humidity
            local_fuel_type = int(fuel_type[i, j])
            
            # Physics-based spread rate
            physics_rate = self.physics_model.rothermel.calculate_spread_rate(
                local_moisture, wind_speed, local_fuel_type
            )
            
            # ML probability
            ml_prob = ml_probabilities[idx] if idx < len(ml_probabilities) else 0.5
            
            # Combine physics and ML predictions
            combined_prob = (physics_rate / 10.0) * 0.6 + ml_prob * 0.4
            combined_prob = np.clip(combined_prob, 0, 1)
            
            # Spread to neighboring cells
            neighbors = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
            
            for di, dj in neighbors:
                ni, nj = i + di, j + dj
                
                if (0 <= ni < self.grid_size and 0 <= nj < self.grid_size):
                    # Check if spread occurs
                    if np.random.rand() < combined_prob * 0.1:  # Scale down probability
                        spread_intensity = fire_grid[i, j] * 0.8
                        new_fire_grid[ni, nj] = max(new_fire_grid[ni, nj], spread_intensity)
        
        return new_fire_grid
    
    def _save_simulation_results(self, 
                                fire_grids: List[List[List[float]]],
                                wind_speed: float,
                                humidity: float,
                                temperature: float,
                                ignition_points: Optional[List[List[int]]]):
        """Save simulation results to JSON file."""
        try:
            # Calculate severity analysis
            final_grid = np.array(fire_grids[-1]) if fire_grids else np.zeros((self.grid_size, self.grid_size))
            severity_analysis = self._calculate_fire_severity(final_grid, wind_speed, humidity)
            
            # Calculate spread range
            max_spread_range, spread_zones = self._calculate_spread_range(fire_grids)
            
            # Get weather analysis
            weather_analysis = self.weather_client.get_fire_weather_index(wind_speed, humidity, temperature)
            
            output_data = {
                'grids': fire_grids,
                'bbox': self.bbox,
                'grid_size': self.grid_size,
                'time_step': self.time_step,
                'wind_speed': wind_speed,
                'humidity': humidity,
                'temperature': temperature,
                'severity_analysis': severity_analysis,
                'max_spread_range_km': max_spread_range,
                'spread_zones': spread_zones,
                'weather_analysis': weather_analysis,
                'ignition_points': ignition_points or config.ignition_points,
                'simulation_metadata': {
                    'total_steps': len(fire_grids),
                    'duration_minutes': len(fire_grids) * self.time_step,
                    'grid_resolution_m': self._calculate_grid_resolution()
                }
            }
            
            # Ensure output directory exists
            os.makedirs('data/output', exist_ok=True)
            
            with open('data/output/simulation_data.json', 'w') as f:
                json.dump(output_data, f, indent=2)
            
            logger.info("Simulation results saved to data/output/simulation_data.json")
            
        except Exception as e:
            logger.error(f"Error saving simulation results: {e}")
    
    def _calculate_fire_severity(self, fire_grid: np.ndarray, wind_speed: float, humidity: float) -> Dict[str, Any]:
        """Calculate comprehensive fire severity metrics."""
        total_cells = fire_grid.size
        active_fire_cells = np.sum(fire_grid > 0)
        burned_percentage = (active_fire_cells / total_cells) * 100
        
        # Calculate average fire intensity
        avg_intensity = np.mean(fire_grid[fire_grid > 0]) if active_fire_cells > 0 else 0
        
        # Calculate spread rate using physics model
        avg_spread_rate = self.physics_model.rothermel.calculate_spread_rate(
            0.2 * humidity, wind_speed  # Approximate fuel moisture
        )
        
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
            'burned_percentage': round(burned_percentage, 2),
            'active_fire_cells': int(active_fire_cells),
            'avg_intensity': round(float(avg_intensity), 3),
            'avg_spread_rate': round(float(avg_spread_rate), 3),
            'severity_level': severity_level,
            'total_cells': int(total_cells)
        }
    
    def _calculate_spread_range(self, fire_grids: List[List[List[float]]]) -> Tuple[float, List[Dict[str, Any]]]:
        """Calculate fire spread range and zones."""
        if not fire_grids:
            return 0.0, []
        
        # Find initial and final fire locations
        initial_fires = np.where(np.array(fire_grids[0]) > 0)
        final_fires = np.where(np.array(fire_grids[-1]) > 0)
        
        if len(initial_fires[0]) == 0 or len(final_fires[0]) == 0:
            return 0.0, []
        
        # Calculate grid resolution
        grid_resolution = self._calculate_grid_resolution()
        
        max_distance = 0.0
        spread_zones = []
        
        for init_i, init_j in zip(initial_fires[0], initial_fires[1]):
            distances = []
            for final_i, final_j in zip(final_fires[0], final_fires[1]):
                # Calculate distance in km
                dist_cells = np.sqrt((final_i - init_i)**2 + (final_j - init_j)**2)
                distance_km = dist_cells * grid_resolution / 1000  # Convert to km
                distances.append(distance_km)
                max_distance = max(max_distance, distance_km)
            
            if distances:
                spread_zones.append({
                    'ignition_point': [int(init_i), int(init_j)],
                    'max_spread_km': round(max(distances), 3),
                    'avg_spread_km': round(np.mean(distances), 3)
                })
        
        return round(max_distance, 3), spread_zones
    
    def _calculate_grid_resolution(self) -> float:
        """Calculate grid resolution in meters."""
        lat_range = self.bbox[3] - self.bbox[1]  # degrees
        lon_range = self.bbox[2] - self.bbox[0]  # degrees
        
        # Approximate conversion (1 degree ≈ 111 km)
        lat_resolution = (lat_range / self.grid_size) * 111000  # meters
        lon_resolution = (lon_range / self.grid_size) * 111000 * np.cos(np.radians((self.bbox[1] + self.bbox[3]) / 2))
        
        return (lat_resolution + lon_resolution) / 2  # Average resolution
    
    def _create_simulation_gif(self, fire_grids: List[List[List[float]]]):
        """Create animated GIF of fire spread."""
        try:
            frames = []
            
            for t, grid in enumerate(fire_grids):
                plt.figure(figsize=(10, 8))
                plt.imshow(grid, cmap='hot', vmin=0, vmax=1, origin='lower')
                plt.title(f"Wildfire Spread - Time: {t * self.time_step} minutes", fontsize=14)
                plt.colorbar(label='Fire Intensity', shrink=0.8)
                plt.xlabel('Grid X')
                plt.ylabel('Grid Y')
                
                frame_path = f"data/output/frame_{t:03d}.png"
                plt.savefig(frame_path, dpi=100, bbox_inches='tight')
                plt.close()
                frames.append(frame_path)
            
            # Create GIF
            with imageio.get_writer('data/output/wildfire_spread.gif', mode='I', duration=0.8) as writer:
                for frame in frames:
                    if os.path.exists(frame):
                        image = imageio.imread(frame)
                        writer.append_data(image)
                        os.remove(frame)  # Clean up frame files
            
            logger.info("Simulation GIF created: data/output/wildfire_spread.gif")
            
        except Exception as e:
            logger.error(f"Error creating simulation GIF: {e}")
    
    def get_simulation_statistics(self) -> Dict[str, Any]:
        """Get comprehensive simulation statistics."""
        try:
            # Get fire statistics
            fire_data = self.firms_client.fetch_fire_data()
            fire_stats = self.firms_client.get_fire_statistics(fire_data)
            
            # Get weather data
            wind_speed, humidity, temperature = self.weather_client.fetch_current_weather()
            weather_index = self.weather_client.get_fire_weather_index(wind_speed, humidity, temperature)
            
            # Get ML model info
            feature_importance = self.ml_model.get_feature_importance()
            
            return {
                'fire_data_stats': fire_stats,
                'weather_index': weather_index,
                'ml_feature_importance': feature_importance,
                'simulation_config': {
                    'grid_size': self.grid_size,
                    'bbox': self.bbox,
                    'duration_min': self.sim_duration,
                    'time_step_min': self.time_step,
                    'grid_resolution_m': self._calculate_grid_resolution()
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting simulation statistics: {e}")
            return {}
