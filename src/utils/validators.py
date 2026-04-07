"""Input validation utilities for the wildfire simulation."""

import re
from typing import List, Tuple, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class ValidationError(Exception):
    """Custom exception for validation errors."""
    pass

def validate_coordinates(lat: float, lng: float) -> Tuple[float, float]:
    """
    Validate latitude and longitude coordinates.
    
    Args:
        lat: Latitude value
        lng: Longitude value
        
    Returns:
        Tuple of validated (lat, lng)
        
    Raises:
        ValidationError: If coordinates are invalid
    """
    try:
        lat = float(lat)
        lng = float(lng)
    except (ValueError, TypeError):
        raise ValidationError("Coordinates must be numeric values")
    
    if not (-90 <= lat <= 90):
        raise ValidationError(f"Latitude must be between -90 and 90, got {lat}")
    
    if not (-180 <= lng <= 180):
        raise ValidationError(f"Longitude must be between -180 and 180, got {lng}")
    
    return lat, lng

def validate_bbox(bbox: List[float]) -> List[float]:
    """
    Validate bounding box coordinates.
    
    Args:
        bbox: List of [min_lon, min_lat, max_lon, max_lat]
        
    Returns:
        Validated bounding box
        
    Raises:
        ValidationError: If bounding box is invalid
    """
    if not isinstance(bbox, list) or len(bbox) != 4:
        raise ValidationError("Bounding box must be a list of 4 coordinates")
    
    try:
        bbox = [float(coord) for coord in bbox]
    except (ValueError, TypeError):
        raise ValidationError("All bounding box coordinates must be numeric")
    
    min_lon, min_lat, max_lon, max_lat = bbox
    
    # Validate individual coordinates
    validate_coordinates(min_lat, min_lon)
    validate_coordinates(max_lat, max_lon)
    
    # Validate bounds
    if min_lon >= max_lon:
        raise ValidationError("Minimum longitude must be less than maximum longitude")
    
    if min_lat >= max_lat:
        raise ValidationError("Minimum latitude must be less than maximum latitude")
    
    return bbox

def validate_grid_coordinates(x: int, y: int, grid_size: int) -> Tuple[int, int]:
    """
    Validate grid coordinates.
    
    Args:
        x: X coordinate
        y: Y coordinate
        grid_size: Size of the grid
        
    Returns:
        Tuple of validated (x, y)
        
    Raises:
        ValidationError: If coordinates are invalid
    """
    try:
        x = int(x)
        y = int(y)
        grid_size = int(grid_size)
    except (ValueError, TypeError):
        raise ValidationError("Grid coordinates must be integers")
    
    if not (0 <= x < grid_size):
        raise ValidationError(f"X coordinate must be between 0 and {grid_size-1}, got {x}")
    
    if not (0 <= y < grid_size):
        raise ValidationError(f"Y coordinate must be between 0 and {grid_size-1}, got {y}")
    
    return x, y

def validate_positive_integer(value: Any, name: str, min_val: int = 1, max_val: Optional[int] = None) -> int:
    """
    Validate that a value is a positive integer within bounds.
    
    Args:
        value: Value to validate
        name: Name of the parameter for error messages
        min_val: Minimum allowed value
        max_val: Maximum allowed value (optional)
        
    Returns:
        Validated integer value
        
    Raises:
        ValidationError: If value is invalid
    """
    try:
        value = int(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{name} must be an integer")
    
    if value < min_val:
        raise ValidationError(f"{name} must be at least {min_val}, got {value}")
    
    if max_val is not None and value > max_val:
        raise ValidationError(f"{name} must be at most {max_val}, got {value}")
    
    return value

def validate_api_key(api_key: str, service_name: str) -> str:
    """
    Validate API key format.
    
    Args:
        api_key: API key to validate
        service_name: Name of the service for error messages
        
    Returns:
        Validated API key
        
    Raises:
        ValidationError: If API key is invalid
    """
    if not isinstance(api_key, str):
        raise ValidationError(f"{service_name} API key must be a string")
    
    api_key = api_key.strip()
    
    if not api_key:
        raise ValidationError(f"{service_name} API key cannot be empty")
    
    if api_key.startswith('YOUR_'):
        raise ValidationError(f"{service_name} API key is not configured (still has placeholder value)")
    
    # Basic format validation (alphanumeric and common special characters)
    if not re.match(r'^[a-zA-Z0-9_-]+$', api_key):
        logger.warning(f"Unusual characters in {service_name} API key")
    
    return api_key

def validate_simulation_request(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate simulation request data.
    
    Args:
        data: Request data dictionary
        
    Returns:
        Validated data dictionary
        
    Raises:
        ValidationError: If request data is invalid
    """
    if not isinstance(data, dict):
        raise ValidationError("Request data must be a dictionary")
    
    validated_data = {}
    
    # Validate coordinates if present
    if 'lat' in data and 'lng' in data:
        lat, lng = validate_coordinates(data['lat'], data['lng'])
        validated_data['lat'] = lat
        validated_data['lng'] = lng
    
    # Validate grid size if present
    if 'grid_size' in data:
        validated_data['grid_size'] = validate_positive_integer(
            data['grid_size'], 'grid_size', min_val=10, max_val=500
        )
    
    # Validate duration if present
    if 'duration' in data:
        validated_data['duration'] = validate_positive_integer(
            data['duration'], 'duration', min_val=1, max_val=1440  # Max 24 hours
        )
    
    # Validate time step if present
    if 'time_step' in data:
        validated_data['time_step'] = validate_positive_integer(
            data['time_step'], 'time_step', min_val=1, max_val=60
        )
    
    return validated_data

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal attacks.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    if not isinstance(filename, str):
        raise ValidationError("Filename must be a string")
    
    # Remove path separators and dangerous characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    filename = re.sub(r'\.\.', '_', filename)  # Prevent directory traversal
    filename = filename.strip('. ')  # Remove leading/trailing dots and spaces
    
    if not filename:
        raise ValidationError("Filename cannot be empty after sanitization")
    
    return filename
