"""Tests for configuration management."""

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open

from src.utils.config import Config
from src.utils.validators import ValidationError


class TestConfig:
    """Test configuration loading and validation."""
    
    def test_config_initialization(self):
        """Test basic config initialization."""
        config = Config()
        assert hasattr(config, '_config')
        assert isinstance(config.grid_size, int)
        assert isinstance(config.area_bbox, list)
        assert len(config.area_bbox) == 4
    
    def test_environment_variable_loading(self):
        """Test loading from environment variables."""
        with patch.dict(os.environ, {
            'GRID_SIZE': '150',
            'SIM_DURATION_MIN': '180',
            'AREA_BBOX': '-121.0,37.0,-119.0,39.0'
        }):
            config = Config()
            assert config.grid_size == 150
            assert config.sim_duration_min == 180
            assert config.area_bbox == [-121.0, 37.0, -119.0, 39.0]
    
    def test_config_validation_grid_size(self):
        """Test grid size validation."""
        with patch.dict(os.environ, {'GRID_SIZE': '5'}):
            with pytest.raises(ValueError, match="GRID_SIZE must be an integer between 10 and 500"):
                Config()
    
    def test_config_validation_bbox(self):
        """Test bounding box validation."""
        with patch.dict(os.environ, {'AREA_BBOX': '-120.0,38.0,-121.0,37.0'}):
            with pytest.raises(ValueError, match="min coordinates must be less than max coordinates"):
                Config()
    
    def test_ignition_points_parsing(self):
        """Test ignition points parsing."""
        with patch.dict(os.environ, {'IGNITION_POINTS': '10,20;30,40;50,60'}):
            config = Config()
            expected = [[10, 20], [30, 40], [50, 60]]
            assert config.ignition_points == expected
    
    def test_config_properties(self):
        """Test config property accessors."""
        config = Config()
        assert isinstance(config.firms_api_key, str)
        assert isinstance(config.owm_api_key, str)
        assert isinstance(config.grid_size, int)
        assert isinstance(config.area_bbox, list)
        assert isinstance(config.sim_duration_min, int)
        assert isinstance(config.time_step_min, int)
        assert isinstance(config.ignition_points, list)
