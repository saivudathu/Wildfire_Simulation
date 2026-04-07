"""OpenWeatherMap API client for fetching weather data."""

import requests
import logging
from typing import Tuple, Dict, Any
from datetime import datetime

from ..utils.config import config
from ..utils.validators import validate_api_key, ValidationError

logger = logging.getLogger(__name__)

class WeatherClient:
    """Client for OpenWeatherMap API."""
    
    def __init__(self):
        self.api_key = config.owm_api_key
        self.base_url = "https://api.openweathermap.org/data/2.5"
        self.timeout = 15
        
    def validate_api_key(self) -> bool:
        """Validate the OpenWeatherMap API key."""
        try:
            validate_api_key(self.api_key, "OpenWeatherMap")
            return True
        except ValidationError:
            return False
    
    def fetch_current_weather(self) -> Tuple[float, float, float]:
        """
        Fetch current weather data for the simulation area.
        
        Returns:
            Tuple of (wind_speed_m_s, humidity_fraction, temperature_celsius)
        """
        if not self.validate_api_key():
            logger.warning("Invalid OpenWeatherMap API key, using default weather data")
            return self._get_default_weather()
        
        bbox = config.area_bbox
        # Use center of bounding box
        lat = (bbox[1] + bbox[3]) / 2
        lon = (bbox[0] + bbox[2]) / 2
        
        url = f"{self.base_url}/weather"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric'
        }
        
        try:
            logger.info(f"Fetching weather data for coordinates: {lat:.4f}, {lon:.4f}")
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract weather parameters
            wind_speed = data.get('wind', {}).get('speed', 5.0)  # m/s
            humidity = data.get('main', {}).get('humidity', 50) / 100  # Convert to fraction
            temperature = data.get('main', {}).get('temp', 25.0)  # Celsius
            
            # Validate ranges
            wind_speed = max(0, min(wind_speed, 50))  # Cap at 50 m/s
            humidity = max(0.1, min(humidity, 1.0))   # Keep between 10% and 100%
            temperature = max(-50, min(temperature, 60))  # Reasonable temperature range
            
            logger.info(f"Weather data: wind={wind_speed:.1f}m/s, humidity={humidity*100:.1f}%, temp={temperature:.1f}°C")
            return wind_speed, humidity, temperature
            
        except requests.exceptions.Timeout:
            logger.error("Timeout while fetching weather data")
            return self._get_default_weather()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching weather data: {e}")
            return self._get_default_weather()
        except (KeyError, ValueError) as e:
            logger.error(f"Error parsing weather data: {e}")
            return self._get_default_weather()
        except Exception as e:
            logger.error(f"Unexpected error fetching weather data: {e}")
            return self._get_default_weather()
    
    def fetch_weather_forecast(self, hours: int = 24) -> Dict[str, Any]:
        """
        Fetch weather forecast for the simulation area.
        
        Args:
            hours: Number of hours to forecast (max 120)
            
        Returns:
            Dictionary with forecast data
        """
        if not self.validate_api_key():
            logger.warning("Invalid OpenWeatherMap API key, cannot fetch forecast")
            return {}
        
        bbox = config.area_bbox
        lat = (bbox[1] + bbox[3]) / 2
        lon = (bbox[0] + bbox[2]) / 2
        
        url = f"{self.base_url}/forecast"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric',
            'cnt': min(hours // 3, 40)  # API returns 3-hour intervals, max 40 entries
        }
        
        try:
            logger.info(f"Fetching weather forecast for {hours} hours")
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            forecast_data = {
                'timestamps': [],
                'wind_speeds': [],
                'humidity_values': [],
                'temperatures': [],
                'weather_conditions': []
            }
            
            for item in data.get('list', []):
                timestamp = datetime.fromtimestamp(item['dt'])
                wind_speed = item.get('wind', {}).get('speed', 5.0)
                humidity = item.get('main', {}).get('humidity', 50) / 100
                temperature = item.get('main', {}).get('temp', 25.0)
                condition = item.get('weather', [{}])[0].get('main', 'Clear')
                
                forecast_data['timestamps'].append(timestamp.isoformat())
                forecast_data['wind_speeds'].append(wind_speed)
                forecast_data['humidity_values'].append(humidity)
                forecast_data['temperatures'].append(temperature)
                forecast_data['weather_conditions'].append(condition)
            
            logger.info(f"Successfully fetched forecast with {len(forecast_data['timestamps'])} data points")
            return forecast_data
            
        except Exception as e:
            logger.error(f"Error fetching weather forecast: {e}")
            return {}
    
    def _get_default_weather(self) -> Tuple[float, float, float]:
        """Get default weather values when API is unavailable."""
        logger.info("Using default weather conditions")
        return 5.0, 0.5, 25.0  # 5 m/s wind, 50% humidity, 25°C
    
    def get_fire_weather_index(self, wind_speed: float, humidity: float, temperature: float) -> Dict[str, Any]:
        """
        Calculate fire weather indices based on current conditions.
        
        Args:
            wind_speed: Wind speed in m/s
            humidity: Relative humidity as fraction (0-1)
            temperature: Temperature in Celsius
            
        Returns:
            Dictionary with fire weather indices
        """
        # Simple fire danger rating based on weather conditions
        # This is a simplified version - real FWI calculations are more complex
        
        # Wind factor (higher wind = higher danger)
        wind_factor = min(wind_speed / 10.0, 1.0)  # Normalize to 0-1
        
        # Humidity factor (lower humidity = higher danger)
        humidity_factor = 1.0 - humidity
        
        # Temperature factor (higher temp = higher danger)
        temp_factor = max(0, min((temperature - 10) / 30.0, 1.0))  # Normalize 10-40°C to 0-1
        
        # Combined fire danger index (0-1 scale)
        fire_danger_index = (wind_factor * 0.4 + humidity_factor * 0.4 + temp_factor * 0.2)
        
        # Categorize danger level
        if fire_danger_index < 0.2:
            danger_level = "Low"
            danger_color = "#4CAF50"
        elif fire_danger_index < 0.4:
            danger_level = "Moderate"
            danger_color = "#FF9800"
        elif fire_danger_index < 0.7:
            danger_level = "High"
            danger_color = "#f44336"
        else:
            danger_level = "Extreme"
            danger_color = "#9C27B0"
        
        return {
            'fire_danger_index': round(fire_danger_index, 3),
            'danger_level': danger_level,
            'danger_color': danger_color,
            'wind_factor': round(wind_factor, 3),
            'humidity_factor': round(humidity_factor, 3),
            'temperature_factor': round(temp_factor, 3),
            'conditions_summary': f"{danger_level} fire danger with {wind_speed:.1f}m/s winds, {humidity*100:.0f}% humidity, {temperature:.1f}°C"
        }
