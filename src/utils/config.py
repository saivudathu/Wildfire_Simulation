"""Configuration management with environment variable support."""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

class Config:
    """Configuration manager for wildfire simulation."""
    
    def __init__(self):
        self._config = self._load_config()
        self._validate_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from environment variables and config file."""
        config = {}
        
        # Load from environment variables first (highest priority)
        config['FIRMS_API_KEY'] = os.getenv('FIRMS_API_KEY', 'YOUR_NASA_FIRMS_KEY')
        config['OWM_API_KEY'] = os.getenv('OWM_API_KEY', 'YOUR_OPENWEATHERMAP_KEY')
        config['GRID_SIZE'] = int(os.getenv('GRID_SIZE', '100'))
        config['SIM_DURATION_MIN'] = int(os.getenv('SIM_DURATION_MIN', '120'))
        config['TIME_STEP_MIN'] = int(os.getenv('TIME_STEP_MIN', '10'))
        
        # Parse bounding box
        bbox_str = os.getenv('AREA_BBOX', '-120.5,37.5,-119.5,38.5')
        config['AREA_BBOX'] = [float(x.strip()) for x in bbox_str.split(',')]
        
        # Parse ignition points
        ignition_str = os.getenv('IGNITION_POINTS', '50,50')
        ignition_points = []
        for point_str in ignition_str.split(';'):
            if point_str.strip():
                x, y = point_str.strip().split(',')
                ignition_points.append([int(x.strip()), int(y.strip())])
        config['IGNITION_POINTS'] = ignition_points
        
        # Flask configuration
        config['FLASK_ENV'] = os.getenv('FLASK_ENV', 'development')
        config['FLASK_DEBUG'] = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
        config['FLASK_HOST'] = os.getenv('FLASK_HOST', '0.0.0.0')
        config['FLASK_PORT'] = int(os.getenv('FLASK_PORT', '5000'))
        
        # Logging configuration
        config['LOG_LEVEL'] = os.getenv('LOG_LEVEL', 'INFO')
        config['LOG_FILE'] = os.getenv('LOG_FILE', 'logs/wildfire_simulation.log')
        
        # Fallback to config.json if environment variables are not set
        config_file_path = Path('data/input/config.json')
        if config_file_path.exists():
            try:
                with open(config_file_path, 'r') as f:
                    file_config = json.load(f)
                
                # Only use file config for missing values
                for key, value in file_config.items():
                    if key not in config or (isinstance(config.get(key), str) and config[key].startswith('YOUR_')):
                        config[key] = value
                        
                logger.info("Loaded fallback configuration from config.json")
            except (FileNotFoundError, json.JSONDecodeError) as e:
                logger.warning(f"Could not load config.json: {e}")
        
        return config
    
    def _validate_config(self) -> None:
        """Validate configuration parameters."""
        required_keys = ['FIRMS_API_KEY', 'OWM_API_KEY', 'GRID_SIZE', 'AREA_BBOX', 
                        'SIM_DURATION_MIN', 'TIME_STEP_MIN', 'IGNITION_POINTS']
        
        for key in required_keys:
            if key not in self._config:
                raise ValueError(f"Missing required configuration key: {key}")
        
        # Validate types and ranges
        if not isinstance(self._config['GRID_SIZE'], int) or not (10 <= self._config['GRID_SIZE'] <= 500):
            raise ValueError("GRID_SIZE must be an integer between 10 and 500")
        
        if not isinstance(self._config['AREA_BBOX'], list) or len(self._config['AREA_BBOX']) != 4:
            raise ValueError("AREA_BBOX must be a list of 4 coordinates [min_lon, min_lat, max_lon, max_lat]")
        
        bbox = self._config['AREA_BBOX']
        if bbox[0] >= bbox[2] or bbox[1] >= bbox[3]:
            raise ValueError("Invalid AREA_BBOX: min coordinates must be less than max coordinates")
        
        if not isinstance(self._config['SIM_DURATION_MIN'], int) or self._config['SIM_DURATION_MIN'] <= 0:
            raise ValueError("SIM_DURATION_MIN must be a positive integer")
        
        if not isinstance(self._config['TIME_STEP_MIN'], int) or self._config['TIME_STEP_MIN'] <= 0:
            raise ValueError("TIME_STEP_MIN must be a positive integer")
        
        if not isinstance(self._config['IGNITION_POINTS'], list):
            raise ValueError("IGNITION_POINTS must be a list of coordinate pairs")
        
        grid_size = self._config['GRID_SIZE']
        for point in self._config['IGNITION_POINTS']:
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError("Each ignition point must be a list of 2 coordinates [x, y]")
            if not (0 <= point[0] < grid_size and 0 <= point[1] < grid_size):
                raise ValueError(f"Ignition point {point} is outside grid bounds (0, 0) to ({grid_size}, {grid_size})")
        
        logger.info("Configuration validation passed")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key."""
        return self._config.get(key, default)
    
    def get_all(self) -> Dict[str, Any]:
        """Get all configuration values."""
        return self._config.copy()
    
    @property
    def firms_api_key(self) -> str:
        return self._config['FIRMS_API_KEY']
    
    @property
    def owm_api_key(self) -> str:
        return self._config['OWM_API_KEY']
    
    @property
    def grid_size(self) -> int:
        return self._config['GRID_SIZE']
    
    @property
    def area_bbox(self) -> List[float]:
        return self._config['AREA_BBOX']
    
    @property
    def sim_duration_min(self) -> int:
        return self._config['SIM_DURATION_MIN']
    
    @property
    def time_step_min(self) -> int:
        return self._config['TIME_STEP_MIN']
    
    @property
    def ignition_points(self) -> List[List[int]]:
        return self._config['IGNITION_POINTS']

# Global configuration instance
config = Config()
