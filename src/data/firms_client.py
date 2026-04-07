"""NASA FIRMS API client for fetching fire hotspot data."""

import requests
import numpy as np
import pandas as pd
import logging
from typing import Optional, Tuple
from io import StringIO

from ..utils.config import config
from ..utils.validators import validate_api_key, ValidationError

logger = logging.getLogger(__name__)

class FIRMSClient:
    """Client for NASA FIRMS (Fire Information for Resource Management System) API."""
    
    def __init__(self):
        self.api_key = config.firms_api_key
        self.base_url = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
        self.timeout = 30
        
    def validate_api_key(self) -> bool:
        """Validate the FIRMS API key."""
        try:
            validate_api_key(self.api_key, "NASA FIRMS")
            return True
        except ValidationError:
            return False
    
    def fetch_fire_data(self, days: int = 1) -> np.ndarray:
        """
        Fetch recent fire hotspots from NASA FIRMS.
        
        Args:
            days: Number of days to look back (1-10)
            
        Returns:
            numpy array with columns [x, y, brightness] in grid coordinates
        """
        if not self.validate_api_key():
            logger.warning("Invalid FIRMS API key, using mock data")
            return self._generate_mock_fire_data()
        
        bbox = config.area_bbox
        grid_size = config.grid_size
        
        # Clamp days to valid range
        days = max(1, min(days, 10))
        
        url = f"{self.base_url}/{self.api_key}/MODIS/{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}/{days}"
        
        try:
            logger.info(f"Fetching FIRMS data for {days} days from: {url}")
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            if not response.text.strip():
                logger.warning("Empty response from FIRMS API")
                return np.array([])
            
            # Parse CSV data
            df = pd.read_csv(StringIO(response.text))
            
            if df.empty:
                logger.info("No fire data available from FIRMS")
                return np.array([])
            
            # Filter for recent, high-confidence fires
            if 'confidence' in df.columns:
                df = df[df['confidence'] >= 50]  # Only high-confidence detections
            
            if df.empty:
                logger.info("No high-confidence fire data available")
                return np.array([])
            
            # Convert lat/lon to grid coordinates
            df['x'] = ((df['longitude'] - bbox[0]) / (bbox[2] - bbox[0])) * grid_size
            df['y'] = ((df['latitude'] - bbox[1]) / (bbox[3] - bbox[1])) * grid_size
            
            # Filter points within grid bounds
            df = df[(df['x'] >= 0) & (df['x'] < grid_size) & 
                   (df['y'] >= 0) & (df['y'] < grid_size)]
            
            if df.empty:
                logger.info("No fire data within simulation bounds")
                return np.array([])
            
            # Extract relevant columns
            fire_data = df[['x', 'y', 'brightness']].values
            
            logger.info(f"Successfully fetched {len(fire_data)} fire hotspots from FIRMS")
            return fire_data
            
        except requests.exceptions.Timeout:
            logger.error("Timeout while fetching FIRMS data")
            return self._generate_mock_fire_data()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching FIRMS data: {e}")
            return self._generate_mock_fire_data()
        except pd.errors.EmptyDataError:
            logger.warning("No data returned from FIRMS API")
            return np.array([])
        except Exception as e:
            logger.error(f"Unexpected error processing FIRMS data: {e}")
            return np.array([])
    
    def _generate_mock_fire_data(self) -> np.ndarray:
        """Generate mock fire data for testing when API is unavailable."""
        logger.info("Generating mock fire data")
        
        grid_size = config.grid_size
        np.random.seed(42)  # For reproducible results
        
        # Generate 3-8 random fire points
        n_fires = np.random.randint(3, 8)
        mock_data = []
        
        for _ in range(n_fires):
            # Keep fires away from edges
            x = np.random.uniform(10, grid_size - 10)
            y = np.random.uniform(10, grid_size - 10)
            brightness = np.random.uniform(300, 400)
            mock_data.append([x, y, brightness])
        
        logger.info(f"Generated {len(mock_data)} mock fire points")
        return np.array(mock_data)
    
    def get_fire_statistics(self, fire_data: np.ndarray) -> dict:
        """
        Calculate statistics for fire data.
        
        Args:
            fire_data: Fire data array
            
        Returns:
            Dictionary with fire statistics
        """
        if len(fire_data) == 0:
            return {
                'total_fires': 0,
                'avg_brightness': 0,
                'max_brightness': 0,
                'min_brightness': 0,
                'coverage_area_km2': 0
            }
        
        bbox = config.area_bbox
        grid_size = config.grid_size
        
        # Calculate area coverage (approximate)
        lat_range = bbox[3] - bbox[1]  # degrees
        lon_range = bbox[2] - bbox[0]  # degrees
        
        # Approximate conversion (1 degree ≈ 111 km)
        area_per_cell = (lat_range / grid_size) * (lon_range / grid_size) * 111 * 111
        coverage_area = len(fire_data) * area_per_cell
        
        return {
            'total_fires': len(fire_data),
            'avg_brightness': float(np.mean(fire_data[:, 2])),
            'max_brightness': float(np.max(fire_data[:, 2])),
            'min_brightness': float(np.min(fire_data[:, 2])),
            'coverage_area_km2': coverage_area
        }
