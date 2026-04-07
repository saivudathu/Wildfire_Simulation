"""Fallback ML model that doesn't require PyTorch for Python 3.13 compatibility."""

import numpy as np
import logging
from typing import Tuple, Dict, Any, Optional, List
from pathlib import Path
import pickle
from datetime import datetime

logger = logging.getLogger(__name__)

class SimpleFireProbabilityModel:
    """Simple fire probability model using basic mathematical functions."""
    
    def __init__(self):
        """Initialize the simple fire probability model."""
        self.feature_names = [
            'fuel_moisture', 'wind_speed', 'temperature', 'fuel_type',
            'humidity', 'slope', 'elevation', 'previous_fire_intensity'
        ]
        self.weights = np.array([
            -0.8,  # fuel_moisture (negative - less moisture = higher fire risk)
            0.3,   # wind_speed (positive - more wind = higher fire risk)
            0.2,   # temperature (positive - higher temp = higher fire risk)
            0.1,   # fuel_type (varies by type)
            -0.4,  # humidity (negative - less humidity = higher fire risk)
            0.2,   # slope (positive - steeper slope = higher fire risk)
            0.05,  # elevation (slight positive effect)
            0.6    # previous_fire_intensity (strong positive effect)
        ])
        self.bias = 0.5
        self.is_trained = True
        
        logger.info("Initialized simple fire probability model (PyTorch fallback)")
    
    def sigmoid(self, x):
        """Sigmoid activation function."""
        return 1 / (1 + np.exp(-np.clip(x, -500, 500)))  # Clip to prevent overflow
    
    def predict(self, features: np.ndarray) -> np.ndarray:
        """
        Predict fire spread probability using simple linear model.
        
        Args:
            features: Input features array
            
        Returns:
            Predicted probabilities
        """
        if features.shape[1] != len(self.feature_names):
            logger.warning(f"Expected {len(self.feature_names)} features, got {features.shape[1]}")
            # Pad or truncate features as needed
            if features.shape[1] < len(self.feature_names):
                padding = np.zeros((features.shape[0], len(self.feature_names) - features.shape[1]))
                features = np.hstack([features, padding])
            else:
                features = features[:, :len(self.feature_names)]
        
        # Simple linear combination with sigmoid activation
        linear_output = np.dot(features, self.weights) + self.bias
        probabilities = self.sigmoid(linear_output)
        
        return probabilities
    
    def generate_training_data(self, n_samples: int = 1000) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate synthetic training data.
        
        Args:
            n_samples: Number of samples to generate
            
        Returns:
            Tuple of (features, labels)
        """
        np.random.seed(42)
        
        features = np.zeros((n_samples, len(self.feature_names)))
        
        # Generate realistic feature distributions
        features[:, 0] = np.random.beta(2, 3, n_samples)  # fuel_moisture
        features[:, 1] = np.random.lognormal(1.5, 0.8, n_samples)  # wind_speed
        features[:, 1] = np.clip(features[:, 1], 0, 20)
        features[:, 2] = np.random.normal(25, 10, n_samples)  # temperature
        features[:, 2] = np.clip(features[:, 2], 0, 50)
        features[:, 3] = np.random.randint(1, 11, n_samples)  # fuel_type
        features[:, 4] = np.random.beta(2, 2, n_samples)  # humidity
        features[:, 5] = np.random.exponential(5, n_samples)  # slope
        features[:, 5] = np.clip(features[:, 5], 0, 45) * np.pi / 180
        features[:, 6] = np.random.lognormal(6, 1, n_samples)  # elevation
        features[:, 6] = np.clip(features[:, 6], 0, 3000)
        features[:, 7] = np.random.beta(1, 4, n_samples)  # previous_fire_intensity
        
        # Generate labels using the model
        labels = self.predict(features)
        
        return features, labels
    
    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get feature importance based on weights.
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        # Use absolute weights as importance
        importance = np.abs(self.weights)
        importance = importance / importance.sum()  # Normalize
        
        return dict(zip(self.feature_names, importance))

class FireSpreadPredictorFallback:
    """Fallback fire spread predictor that doesn't require PyTorch."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize the fallback predictor."""
        self.model = SimpleFireProbabilityModel()
        self.scaler = None
        self.feature_names = self.model.feature_names
        self.model_path = model_path or 'models/fire_spread_model_fallback.pkl'
        self.training_history = []
        
        # Create models directory
        Path(self.model_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize simple scaler
        self._initialize_scaler()
        
        logger.info("Initialized fallback fire spread predictor")
    
    def _initialize_scaler(self):
        """Initialize a simple feature scaler."""
        # Generate sample data to fit scaler
        sample_features, _ = self.model.generate_training_data(1000)
        
        # Simple standardization
        self.feature_means = np.mean(sample_features, axis=0)
        self.feature_stds = np.std(sample_features, axis=0)
        self.feature_stds[self.feature_stds == 0] = 1  # Avoid division by zero
    
    def _scale_features(self, features: np.ndarray) -> np.ndarray:
        """Scale features using simple standardization."""
        return (features - self.feature_means) / self.feature_stds
    
    def generate_training_data(self, n_samples: int = 1000) -> Tuple[np.ndarray, np.ndarray]:
        """Generate training data."""
        return self.model.generate_training_data(n_samples)
    
    def train(self, features: np.ndarray, labels: np.ndarray, **kwargs) -> Dict[str, List[float]]:
        """
        Mock training function (model is already 'trained').
        
        Returns:
            Mock training history
        """
        logger.info("Using pre-configured fallback model (no training needed)")
        
        # Mock training history
        history = {
            'train_loss': [0.5, 0.4, 0.3, 0.25, 0.2],
            'val_loss': [0.55, 0.45, 0.35, 0.3, 0.25]
        }
        
        self.training_history = history
        return history
    
    def predict(self, features: np.ndarray) -> np.ndarray:
        """Predict fire spread probability."""
        # Scale features
        scaled_features = self._scale_features(features)
        
        # Predict using simple model
        return self.model.predict(scaled_features)
    
    def save_model(self):
        """Save the model."""
        try:
            model_data = {
                'model': self.model,
                'feature_means': self.feature_means,
                'feature_stds': self.feature_stds,
                'feature_names': self.feature_names,
                'training_history': self.training_history,
                'timestamp': datetime.now().isoformat()
            }
            
            with open(self.model_path, 'wb') as f:
                pickle.dump(model_data, f)
            
            logger.info(f"Fallback model saved to {self.model_path}")
            
        except Exception as e:
            logger.error(f"Error saving fallback model: {e}")
    
    def load_model(self):
        """Load the model."""
        try:
            with open(self.model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model = model_data['model']
            self.feature_means = model_data['feature_means']
            self.feature_stds = model_data['feature_stds']
            self.feature_names = model_data.get('feature_names', self.feature_names)
            self.training_history = model_data.get('training_history', [])
            
            logger.info(f"Fallback model loaded from {self.model_path}")
            
        except Exception as e:
            logger.error(f"Error loading fallback model: {e}")
            # Keep using default model
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance."""
        return self.model.get_feature_importance()
