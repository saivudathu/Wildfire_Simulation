"""Physics-based fire spread models."""

import numpy as np
import logging
from typing import Tuple, Dict, Any

logger = logging.getLogger(__name__)

class RothermellModel:
    """Implementation of Rothermel fire spread model."""
    
    def __init__(self):
        """Initialize the Rothermel model with fuel type parameters."""
        # Fuel type parameters (simplified - real implementation would have more fuel types)
        self.fuel_parameters = {
            1: {'sigma': 3500, 'delta': 1.0, 'mx_dead': 0.12, 'h': 8000},  # Short grass
            2: {'sigma': 2000, 'delta': 1.0, 'mx_dead': 0.15, 'h': 8000},  # Timber grass
            3: {'sigma': 1500, 'delta': 2.5, 'mx_dead': 0.25, 'h': 8000},  # Tall grass
            4: {'sigma': 2000, 'delta': 6.0, 'mx_dead': 0.20, 'h': 8000},  # Chaparral
            5: {'sigma': 2000, 'delta': 2.0, 'mx_dead': 0.20, 'h': 8000},  # Brush
            6: {'sigma': 1750, 'delta': 2.5, 'mx_dead': 0.25, 'h': 8000},  # Dormant brush
            7: {'sigma': 1750, 'delta': 2.5, 'mx_dead': 0.40, 'h': 8000},  # Southern rough
            8: {'sigma': 2000, 'delta': 0.2, 'mx_dead': 0.30, 'h': 8000},  # Closed timber litter
            9: {'sigma': 2500, 'delta': 0.2, 'mx_dead': 0.25, 'h': 8000},  # Hardwood litter
            10: {'sigma': 2000, 'delta': 1.0, 'mx_dead': 0.25, 'h': 8000}, # Timber litter
        }
    
    def calculate_spread_rate(self, 
                            fuel_moisture: float, 
                            wind_speed: float, 
                            fuel_type: int = 1,
                            slope: float = 0.0,
                            fuel_load: float = 0.5) -> float:
        """
        Calculate rate of spread using Rothermel model.
        
        Args:
            fuel_moisture: Fuel moisture content (0-1)
            wind_speed: Wind speed in m/s
            fuel_type: Fuel type index (1-10)
            slope: Slope in radians
            fuel_load: Fuel load factor (0-1)
            
        Returns:
            Rate of spread in m/min
        """
        try:
            # Get fuel parameters
            fuel_params = self.fuel_parameters.get(fuel_type, self.fuel_parameters[1])
            
            # Basic Rothermel calculations (simplified)
            sigma = fuel_params['sigma']  # Surface area to volume ratio
            delta = fuel_params['delta']  # Fuel bed depth
            mx_dead = fuel_params['mx_dead']  # Moisture of extinction
            h = fuel_params['h']  # Heat content
            
            # Moisture damping coefficient
            if fuel_moisture >= mx_dead:
                eta_M = 0.0  # No spread if moisture exceeds extinction
            else:
                eta_M = 1.0 - 2.59 * (fuel_moisture / mx_dead) + 5.11 * (fuel_moisture / mx_dead)**2 - 3.52 * (fuel_moisture / mx_dead)**3
                eta_M = max(0.0, eta_M)
            
            # Wind coefficient (simplified)
            # Convert wind speed from m/s to ft/min for Rothermel equations
            wind_speed_ft_min = wind_speed * 196.85
            
            # Wind factor
            B = 0.02526 * sigma**0.54
            C = 7.47 * np.exp(-0.133 * sigma**0.55)
            E = 0.715 * np.exp(-3.59e-4 * sigma)
            
            phi_w = C * (wind_speed_ft_min / 60)**B * (sigma / 192)**(-E)
            
            # Slope factor
            phi_s = 5.275 * (sigma**(-0.3)) * (np.tan(slope)**2)
            
            # Reaction intensity (simplified)
            gamma_max = sigma**1.5 / (495 + 0.0594 * sigma**1.5)
            gamma = gamma_max * fuel_load
            
            # Heat sink
            epsilon = np.exp(-138 / sigma)
            Qig = 250 + 1116 * fuel_moisture  # Heat of pre-ignition
            
            # Rate of spread calculation
            IR = gamma * h * eta_M  # Reaction intensity
            xi = (192 + 0.2595 * sigma)**(-1) * np.exp((0.792 + 0.681 * sigma**0.5) * (fuel_load + 0.1))
            
            # Basic rate of spread (no wind, no slope)
            R0 = IR * xi / (0.3048 * epsilon * Qig)  # Convert to m/min
            
            # Apply wind and slope effects
            R = R0 * (1 + phi_w + phi_s)
            
            # Apply reasonable bounds
            R = max(0.0, min(R, 50.0))  # Cap at 50 m/min
            
            return R
            
        except Exception as e:
            logger.error(f"Error in Rothermel calculation: {e}")
            # Fallback to simple empirical model
            return self._simple_spread_rate(fuel_moisture, wind_speed, slope)
    
    def _simple_spread_rate(self, fuel_moisture: float, wind_speed: float, slope: float = 0.0) -> float:
        """
        Simplified empirical fire spread rate calculation.
        
        Args:
            fuel_moisture: Fuel moisture content (0-1)
            wind_speed: Wind speed in m/s
            slope: Slope in radians
            
        Returns:
            Rate of spread in m/min
        """
        # Simple empirical relationship
        base_rate = 1.0  # Base spread rate in m/min
        
        # Wind effect (increases spread rate)
        wind_factor = 1.0 + (wind_speed * 0.3)
        
        # Moisture effect (decreases spread rate)
        moisture_factor = 1.0 / (1.0 + fuel_moisture * 5.0)
        
        # Slope effect (increases spread rate uphill)
        slope_factor = 1.0 + np.tan(slope)
        
        rate = base_rate * wind_factor * moisture_factor * slope_factor
        
        # Apply bounds
        return max(0.1, min(rate, 20.0))

class FireBehaviorModel:
    """Comprehensive fire behavior model combining multiple physics approaches."""
    
    def __init__(self):
        self.rothermel = RothermellModel()
    
    def calculate_fire_intensity(self, 
                                rate_of_spread: float, 
                                fuel_load: float, 
                                heat_content: float = 18000) -> float:
        """
        Calculate fire line intensity (Byram's equation).
        
        Args:
            rate_of_spread: Rate of spread in m/min
            fuel_load: Available fuel load in kg/m²
            heat_content: Heat content of fuel in kJ/kg
            
        Returns:
            Fire line intensity in kW/m
        """
        # Byram's fire intensity equation: I = H * w * r
        # Where H = heat content, w = fuel consumed, r = rate of spread
        intensity = heat_content * fuel_load * rate_of_spread / 60  # Convert to kW/m
        return max(0.0, intensity)
    
    def calculate_flame_length(self, fire_intensity: float) -> float:
        """
        Calculate flame length from fire intensity.
        
        Args:
            fire_intensity: Fire line intensity in kW/m
            
        Returns:
            Flame length in meters
        """
        # Byram's flame length equation: L = 0.0775 * I^0.46
        if fire_intensity <= 0:
            return 0.0
        
        flame_length = 0.0775 * (fire_intensity ** 0.46)
        return max(0.0, min(flame_length, 100.0))  # Cap at reasonable maximum
    
    def calculate_spotting_distance(self, 
                                  flame_length: float, 
                                  wind_speed: float, 
                                  terrain_height: float = 0.0) -> float:
        """
        Calculate maximum spotting distance.
        
        Args:
            flame_length: Flame length in meters
            wind_speed: Wind speed in m/s
            terrain_height: Height above surrounding terrain in meters
            
        Returns:
            Maximum spotting distance in meters
        """
        if flame_length <= 0 or wind_speed <= 0:
            return 0.0
        
        # Simplified spotting model based on Albini's work
        # Real implementation would be much more complex
        base_distance = flame_length * wind_speed * 2.0
        height_factor = 1.0 + terrain_height / 100.0
        
        spotting_distance = base_distance * height_factor
        return max(0.0, min(spotting_distance, 5000.0))  # Cap at 5km
    
    def get_fire_behavior_metrics(self, 
                                fuel_moisture: float,
                                wind_speed: float,
                                fuel_type: int = 1,
                                fuel_load: float = 0.5,
                                slope: float = 0.0) -> Dict[str, float]:
        """
        Calculate comprehensive fire behavior metrics.
        
        Args:
            fuel_moisture: Fuel moisture content (0-1)
            wind_speed: Wind speed in m/s
            fuel_type: Fuel type index
            fuel_load: Fuel load in kg/m²
            slope: Slope in radians
            
        Returns:
            Dictionary with fire behavior metrics
        """
        # Calculate rate of spread
        ros = self.rothermel.calculate_spread_rate(
            fuel_moisture, wind_speed, fuel_type, slope, fuel_load
        )
        
        # Calculate fire intensity
        intensity = self.calculate_fire_intensity(ros, fuel_load)
        
        # Calculate flame length
        flame_length = self.calculate_flame_length(intensity)
        
        # Calculate spotting distance
        spotting_distance = self.calculate_spotting_distance(flame_length, wind_speed)
        
        return {
            'rate_of_spread_m_min': round(ros, 3),
            'fire_intensity_kw_m': round(intensity, 1),
            'flame_length_m': round(flame_length, 2),
            'spotting_distance_m': round(spotting_distance, 1),
            'fuel_moisture': fuel_moisture,
            'wind_speed_m_s': wind_speed,
            'fuel_type': fuel_type
        }
