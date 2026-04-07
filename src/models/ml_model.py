"""Enhanced machine learning models for fire spread prediction with fallback support."""

import numpy as np
import logging
from typing import Tuple, Dict, Any, Optional, List
from pathlib import Path
import pickle
from datetime import datetime

logger = logging.getLogger(__name__)

# Try to import PyTorch, fall back to simple model if not available
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    TORCH_AVAILABLE = True
    logger.info("PyTorch available, using enhanced neural network")
except ImportError:
    logger.warning("PyTorch not available, using fallback model")
    TORCH_AVAILABLE = False

def FireSpreadPredictor(model_path: Optional[str] = None):
    """Factory function to create appropriate predictor based on available libraries."""
    if TORCH_AVAILABLE:
        return PyTorchFireSpreadPredictor(model_path)
    else:
        # Import fallback here to avoid circular imports
        from .ml_model_fallback import FireSpreadPredictorFallback
        logger.info("Using fallback fire spread predictor")
        return FireSpreadPredictorFallback(model_path)

if TORCH_AVAILABLE:
    class EnhancedFireProbNN(nn.Module):
        """Enhanced neural network for fire spread probability prediction."""
        
        def __init__(self, input_size: int = 8, hidden_sizes: List[int] = [64, 32, 16], dropout_rate: float = 0.2):
            """Initialize the enhanced fire probability neural network."""
            super().__init__()
            
            self.input_size = input_size
            self.hidden_sizes = hidden_sizes
            self.dropout_rate = dropout_rate
            
            # Build network layers
            layers = []
            prev_size = input_size
            
            for hidden_size in hidden_sizes:
                layers.extend([
                    nn.Linear(prev_size, hidden_size),
                    nn.BatchNorm1d(hidden_size),
                    nn.ReLU(),
                    nn.Dropout(dropout_rate)
                ])
                prev_size = hidden_size
            
            # Output layer
            layers.append(nn.Linear(prev_size, 1))
            layers.append(nn.Sigmoid())
            
            self.network = nn.Sequential(*layers)
            self._initialize_weights()
        
        def _initialize_weights(self):
            """Initialize network weights using Xavier initialization."""
            for module in self.modules():
                if isinstance(module, nn.Linear):
                    nn.init.xavier_uniform_(module.weight)
                    nn.init.constant_(module.bias, 0)
        
        def forward(self, x: torch.Tensor) -> torch.Tensor:
            """Forward pass through the network."""
            return self.network(x)

    class PyTorchFireSpreadPredictor:
        """PyTorch-based fire spread predictor."""
        
        def __init__(self, model_path: Optional[str] = None):
            """Initialize the PyTorch fire spread predictor."""
            self.model = None
            self.scaler = None
            self.feature_names = [
                'fuel_moisture', 'wind_speed', 'temperature', 'fuel_type',
                'humidity', 'slope', 'elevation', 'previous_fire_intensity'
            ]
            self.model_path = model_path or 'models/fire_spread_model.pth'
            self.training_history = []
            
            # Create models directory
            Path(self.model_path).parent.mkdir(parents=True, exist_ok=True)
            
            # Try to load existing model
            if Path(self.model_path).exists():
                self.load_model()
            else:
                self._initialize_model()
        
        def _initialize_model(self):
            """Initialize a new model with default architecture."""
            self.model = EnhancedFireProbNN(
                input_size=len(self.feature_names),
                hidden_sizes=[64, 32, 16],
                dropout_rate=0.2
            )
            
            # Initialize simple scaler (will be replaced during training)
            try:
                from sklearn.preprocessing import StandardScaler
                self.scaler = StandardScaler()
            except ImportError:
                logger.warning("scikit-learn not available, using simple scaler")
                self.scaler = None
            
            logger.info("Initialized new PyTorch fire spread prediction model")
        
        def generate_training_data(self, n_samples: int = 10000) -> Tuple[np.ndarray, np.ndarray]:
            """Generate synthetic training data based on fire physics."""
            logger.info(f"Generating {n_samples} synthetic training samples")
            
            np.random.seed(42)  # For reproducibility
            
            # Generate features
            features = np.zeros((n_samples, len(self.feature_names)))
            
            # Fuel moisture (0-1, higher values less likely to burn)
            features[:, 0] = np.random.beta(2, 3, n_samples)  # Skewed towards lower moisture
            
            # Wind speed (0-20 m/s, log-normal distribution)
            features[:, 1] = np.random.lognormal(1.5, 0.8, n_samples)
            features[:, 1] = np.clip(features[:, 1], 0, 20)
            
            # Temperature (0-50°C, normal distribution around 25°C)
            features[:, 2] = np.random.normal(25, 10, n_samples)
            features[:, 2] = np.clip(features[:, 2], 0, 50)
            
            # Fuel type (1-10, discrete uniform)
            features[:, 3] = np.random.randint(1, 11, n_samples)
            
            # Humidity (0-1, beta distribution)
            features[:, 4] = np.random.beta(2, 2, n_samples)
            
            # Slope (0-45 degrees, exponential distribution)
            features[:, 5] = np.random.exponential(5, n_samples)
            features[:, 5] = np.clip(features[:, 5], 0, 45) * np.pi / 180  # Convert to radians
            
            # Elevation (0-3000m, log-normal)
            features[:, 6] = np.random.lognormal(6, 1, n_samples)
            features[:, 6] = np.clip(features[:, 6], 0, 3000)
            
            # Previous fire intensity (0-1, beta distribution)
            features[:, 7] = np.random.beta(1, 4, n_samples)  # Skewed towards lower values
            
            # Generate labels based on physics-informed rules
            labels = self._generate_physics_based_labels(features)
            
            return features, labels
        
        def _generate_physics_based_labels(self, features: np.ndarray) -> np.ndarray:
            """Generate labels based on fire physics principles."""
            n_samples = features.shape[0]
            labels = np.zeros(n_samples)
            
            for i in range(n_samples):
                fuel_moisture = features[i, 0]
                wind_speed = features[i, 1]
                temperature = features[i, 2]
                fuel_type = features[i, 3]
                humidity = features[i, 4]
                slope = features[i, 5]
                elevation = features[i, 6]
                prev_intensity = features[i, 7]
                
                # Base probability from fuel moisture (most important factor)
                prob = 1.0 - fuel_moisture
                
                # Wind effect (increases probability)
                prob *= (1.0 + wind_speed * 0.1)
                
                # Temperature effect
                temp_factor = max(0, (temperature - 10) / 40)  # Normalize 10-50°C
                prob *= (0.5 + temp_factor * 0.5)
                
                # Humidity effect (inverse)
                prob *= (1.5 - humidity)
                
                # Fuel type effect (simplified)
                fuel_factor = {1: 1.2, 2: 1.0, 3: 1.1, 4: 0.9, 5: 0.8,
                              6: 0.7, 7: 0.6, 8: 0.5, 9: 0.4, 10: 0.3}.get(int(fuel_type), 1.0)
                prob *= fuel_factor
                
                # Slope effect (uphill spread)
                prob *= (1.0 + np.sin(slope) * 0.5)
                
                # Previous fire intensity effect
                prob *= (0.7 + prev_intensity * 0.6)
                
                # Add some noise
                prob += np.random.normal(0, 0.1)
                
                # Normalize to [0, 1]
                labels[i] = np.clip(prob, 0, 1)
            
            return labels
        
        def train(self, features: np.ndarray, labels: np.ndarray, 
                  epochs: int = 200, batch_size: int = 64, learning_rate: float = 0.001,
                  validation_split: float = 0.2) -> Dict[str, List[float]]:
            """Train the fire spread prediction model."""
            logger.info(f"Training PyTorch model with {len(features)} samples for {epochs} epochs")
            
            # Prepare data
            try:
                from sklearn.model_selection import train_test_split
                from sklearn.preprocessing import StandardScaler
                
                # Split data
                X_train, X_val, y_train, y_val = train_test_split(
                    features, labels, test_size=validation_split, random_state=42
                )
                
                # Scale features
                self.scaler = StandardScaler()
                X_train_scaled = self.scaler.fit_transform(X_train)
                X_val_scaled = self.scaler.transform(X_val)
                
            except ImportError:
                logger.warning("scikit-learn not available, using simple preprocessing")
                # Simple train/val split
                split_idx = int(len(features) * (1 - validation_split))
                X_train, X_val = features[:split_idx], features[split_idx:]
                y_train, y_val = labels[:split_idx], labels[split_idx:]
                
                # Simple standardization
                mean = np.mean(X_train, axis=0)
                std = np.std(X_train, axis=0)
                std[std == 0] = 1  # Avoid division by zero
                
                X_train_scaled = (X_train - mean) / std
                X_val_scaled = (X_val - mean) / std
                
                # Store for later use
                self.scaler = {'mean': mean, 'std': std}
            
            # Convert to tensors
            X_train_tensor = torch.FloatTensor(X_train_scaled)
            y_train_tensor = torch.FloatTensor(y_train).unsqueeze(1)
            X_val_tensor = torch.FloatTensor(X_val_scaled)
            y_val_tensor = torch.FloatTensor(y_val).unsqueeze(1)
            
            # Create data loaders
            from torch.utils.data import TensorDataset, DataLoader
            train_dataset = TensorDataset(X_train_tensor, y_train_tensor)
            train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
            
            # Initialize model if needed
            if self.model is None:
                self._initialize_model()
            
            # Setup training
            criterion = nn.MSELoss()
            optimizer = torch.optim.Adam(self.model.parameters(), lr=learning_rate, weight_decay=1e-5)
            scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=20, factor=0.5)
            
            # Training loop
            history = {'train_loss': [], 'val_loss': []}
            best_val_loss = float('inf')
            patience_counter = 0
            
            for epoch in range(epochs):
                # Training phase
                self.model.train()
                train_losses = []
                
                for batch_X, batch_y in train_loader:
                    optimizer.zero_grad()
                    outputs = self.model(batch_X)
                    loss = criterion(outputs, batch_y)
                    loss.backward()
                    optimizer.step()
                    train_losses.append(loss.item())
                
                avg_train_loss = np.mean(train_losses)
                
                # Validation phase
                self.model.eval()
                with torch.no_grad():
                    val_outputs = self.model(X_val_tensor)
                    val_loss = criterion(val_outputs, y_val_tensor).item()
                
                # Update learning rate
                scheduler.step(val_loss)
                
                # Record history
                history['train_loss'].append(avg_train_loss)
                history['val_loss'].append(val_loss)
                
                # Early stopping
                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                    # Save best model
                    self.save_model()
                else:
                    patience_counter += 1
                    if patience_counter >= 30:
                        logger.info(f"Early stopping at epoch {epoch}")
                        break
                
                if epoch % 50 == 0:
                    logger.info(f"Epoch {epoch}: Train Loss = {avg_train_loss:.4f}, Val Loss = {val_loss:.4f}")
            
            self.training_history = history
            logger.info(f"Training completed. Best validation loss: {best_val_loss:.4f}")
            
            return history
        
        def predict(self, features: np.ndarray) -> np.ndarray:
            """Predict fire spread probability."""
            if self.model is None or self.scaler is None:
                logger.warning("Model not trained, using random predictions")
                return np.random.rand(len(features))
            
            # Scale features
            if hasattr(self.scaler, 'transform'):
                features_scaled = self.scaler.transform(features)
            else:
                # Simple scaler
                features_scaled = (features - self.scaler['mean']) / self.scaler['std']
            
            # Convert to tensor
            features_tensor = torch.FloatTensor(features_scaled)
            
            # Predict
            self.model.eval()
            with torch.no_grad():
                predictions = self.model(features_tensor)
            
            return predictions.numpy().flatten()
        
        def save_model(self):
            """Save the trained model and scaler."""
            try:
                model_data = {
                    'model_state_dict': self.model.state_dict(),
                    'scaler': self.scaler,
                    'feature_names': self.feature_names,
                    'training_history': self.training_history,
                    'timestamp': datetime.now().isoformat()
                }
                
                torch.save(model_data, self.model_path)
                logger.info(f"PyTorch model saved to {self.model_path}")
                
            except Exception as e:
                logger.error(f"Error saving PyTorch model: {e}")
        
        def load_model(self):
            """Load a saved model and scaler."""
            try:
                model_data = torch.load(self.model_path, map_location='cpu')
                
                # Initialize model with correct architecture
                self._initialize_model()
                
                # Load state
                self.model.load_state_dict(model_data['model_state_dict'])
                self.scaler = model_data['scaler']
                self.feature_names = model_data.get('feature_names', self.feature_names)
                self.training_history = model_data.get('training_history', [])
                
                logger.info(f"PyTorch model loaded from {self.model_path}")
                
            except Exception as e:
                logger.error(f"Error loading PyTorch model: {e}")
                self._initialize_model()
        
        def get_feature_importance(self) -> Dict[str, float]:
            """Calculate feature importance using gradient-based method."""
            if self.model is None:
                return {}
            
            # Generate sample data
            sample_features, _ = self.generate_training_data(1000)
            
            if hasattr(self.scaler, 'transform'):
                sample_features_scaled = self.scaler.transform(sample_features)
            else:
                sample_features_scaled = (sample_features - self.scaler['mean']) / self.scaler['std']
            
            sample_tensor = torch.FloatTensor(sample_features_scaled)
            sample_tensor.requires_grad_(True)
            
            # Forward pass
            self.model.eval()
            outputs = self.model(sample_tensor)
            
            # Calculate gradients
            gradients = torch.autograd.grad(
                outputs.sum(), sample_tensor, create_graph=True
            )[0]
            
            # Calculate importance as mean absolute gradient
            importance = torch.abs(gradients).mean(dim=0).detach().numpy()
            
            # Normalize
            importance = importance / importance.sum()
            
            return dict(zip(self.feature_names, importance))

else:
    # Placeholder classes when PyTorch is not available
    class EnhancedFireProbNN:
        def __init__(self, *args, **kwargs):
            raise ImportError("PyTorch not available")
    
    class PyTorchFireSpreadPredictor:
        def __init__(self, *args, **kwargs):
            raise ImportError("PyTorch not available")
