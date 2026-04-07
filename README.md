# 🔥 Enhanced Wildfire Simulation Web App

A modern, Flask-based web application for simulating and visualizing wildfire spread using advanced hybrid modeling techniques, real-time data integration, and interactive visualization.

## ✨ Features

### Core Functionality
- **Interactive Map Visualization** - Real-time fire spread visualization using Leaflet.js
- **Hybrid Modeling** - Combines physics-based Rothermel model with machine learning
- **Real-time Data Integration** - NASA FIRMS fire data and OpenWeatherMap weather data
- **Custom Ignition Points** - Click-to-select fire starting locations
- **Animated Simulations** - Time-stepped fire spread animations
- **Comprehensive Analytics** - Fire severity analysis, spread range calculations, and weather indices

### Technical Improvements
- **Modular Architecture** - Clean separation of concerns with organized modules
- **Enhanced Security** - Environment-based configuration and input validation
- **Comprehensive Logging** - Structured logging with rotation and levels
- **Error Handling** - Robust error handling and user feedback
- **API Endpoints** - RESTful API with health checks and statistics
- **Performance Optimization** - Vectorized operations and efficient algorithms

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd wildfire_simulation
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env file with your API keys
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Open in browser**
   ```
   http://localhost:5000
   ```

## 🔧 Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure:

```env
# API Keys
FIRMS_API_KEY=your_nasa_firms_key
OWM_API_KEY=your_openweathermap_key

# Simulation Parameters
GRID_SIZE=100
SIM_DURATION_MIN=120
TIME_STEP_MIN=10
AREA_BBOX=-120.5,37.5,-119.5,38.5
IGNITION_POINTS=50,50

# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
FLASK_HOST=0.0.0.0
FLASK_PORT=5000

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/wildfire_simulation.log
```

### API Keys Setup

1. **NASA FIRMS API Key**
   - Visit: https://firms.modaps.eosdis.nasa.gov/api/
   - Register for a free API key
   - Add to `.env` file

2. **OpenWeatherMap API Key**
   - Visit: https://openweathermap.org/api
   - Sign up for a free account
   - Get your API key
   - Add to `.env` file

## 📁 Project Structure

```
wildfire_simulation/
├── src/                          # Source code modules
│   ├── data/                     # Data fetching clients
│   │   ├── firms_client.py       # NASA FIRMS API client
│   │   └── weather_client.py     # OpenWeatherMap API client
│   ├── models/                   # Modeling components
│   │   ├── physics_model.py      # Rothermel fire physics model
│   │   └── ml_model.py           # Enhanced neural network model
│   ├── simulation/               # Simulation engine
│   │   └── engine.py             # Main simulation engine
│   └── utils/                    # Utilities
│       ├── config.py             # Configuration management
│       ├── logging_config.py     # Logging setup
│       └── validators.py         # Input validation
├── static/                       # Frontend assets
│   ├── css/style.css            # Enhanced styling
│   └── js/script.js             # Interactive functionality
├── templates/                    # HTML templates
│   └── index.html               # Main interface
├── data/                        # Data directories
│   ├── input/config.json        # Configuration file
│   └── output/                  # Simulation outputs
├── logs/                        # Log files
├── .env.example                 # Environment template
├── .gitignore                   # Git ignore rules
├── requirements.txt             # Python dependencies
├── app.py                       # Flask application
└── README.md                    # This file
```

## 🔬 Models & Algorithms

### Physics-Based Model (Rothermel)
- **Rate of Spread Calculation** - Based on fuel moisture, wind speed, and terrain
- **Fire Intensity** - Byram's fire line intensity equation
- **Flame Length** - Calculated from fire intensity
- **Spotting Distance** - Wind-driven ember transport

### Machine Learning Model
- **Enhanced Neural Network** - Multi-layer architecture with batch normalization
- **Feature Engineering** - 8 input features including weather and fuel data
- **Physics-Informed Training** - Synthetic data based on fire physics principles
- **Hybrid Prediction** - Combines ML probability with physics-based rates

### Data Sources
- **NASA FIRMS** - Real-time fire hotspot data from MODIS satellites
- **OpenWeatherMap** - Current weather conditions and forecasts
- **Synthetic Vegetation** - Procedurally generated fuel moisture and type grids

## 🌐 API Endpoints

### Core Endpoints
- `GET /` - Main web interface
- `GET /simulation_data` - Get simulation results
- `POST /run_new_simulation` - Trigger new simulation
- `POST /run_custom_simulation` - Run with custom ignition point

### API Endpoints
- `GET /api/health` - Health check
- `GET /api/statistics` - Simulation statistics
- `GET /api/config` - Current configuration

## 🎮 Usage Guide

### Basic Simulation
1. Open the web interface
2. Click "Play" to start animation
3. Use time slider to navigate through simulation
4. View fire severity metrics in info panels

### Custom Ignition Points
1. Click "Select Location" button
2. Click on map to choose ignition point
3. Simulation runs automatically with new starting point
4. View spread analysis with range circles

### Controls
- **Play/Pause** - Control animation playback
- **Reset** - Return to beginning of simulation
- **New Simulation** - Generate fresh simulation data
- **Select Location** - Choose custom ignition points

## 🔍 Monitoring & Logging

### Log Files
- Application logs: `logs/wildfire_simulation.log`
- Rotating logs with 10MB max size
- 5 backup files retained

### Health Monitoring
- Health check endpoint: `/api/health`
- Service status monitoring
- Error tracking and reporting

## 🧪 Development

### Adding New Features
1. Follow modular architecture in `src/` directory
2. Add appropriate logging and error handling
3. Update configuration if needed
4. Add validation for new inputs

### Testing
```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests (when implemented)
pytest tests/
```

### Code Quality
- Follow PEP 8 style guidelines
- Use type hints where appropriate
- Add comprehensive docstrings
- Implement proper error handling

## 🐛 Troubleshooting

### Common Issues

1. **API Key Errors**
   - Verify API keys in `.env` file
   - Check API key validity and quotas
   - Application falls back to mock data if APIs fail

2. **Import Errors**
   - Ensure virtual environment is activated
   - Install all requirements: `pip install -r requirements.txt`
   - Check Python version compatibility

3. **Simulation Errors**
   - Check log files for detailed error messages
   - Verify configuration parameters
   - Ensure output directories exist

4. **Performance Issues**
   - Reduce grid size for faster simulations
   - Decrease simulation duration
   - Check available system memory

### Debug Mode
Set `FLASK_DEBUG=True` in `.env` for detailed error messages.

## 📊 Performance Metrics

### Simulation Performance
- **Grid Size**: 100x100 (configurable)
- **Time Steps**: ~12 steps for 2-hour simulation
- **Processing Time**: ~30-60 seconds per simulation
- **Memory Usage**: ~100-200MB during simulation

### Optimization Features
- Vectorized NumPy operations
- Batch ML predictions
- Efficient neighbor calculations
- Memory-conscious grid processing

## 🔮 Future Enhancements

### Planned Features
- **Database Integration** - PostgreSQL for simulation history
- **Real-time Updates** - WebSocket connections for live data
- **3D Visualization** - Three.js terrain and fire visualization
- **Mobile App** - React Native mobile interface
- **Advanced ML** - Transformer models for temporal prediction

### Research Areas
- **Climate Integration** - Long-term climate data analysis
- **Evacuation Planning** - Route optimization algorithms
- **Economic Impact** - Cost-benefit analysis tools
- **Satellite Integration** - Real-time satellite imagery

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- NASA FIRMS for fire data API
- OpenWeatherMap for weather data API
- Rothermel fire spread model research
- Leaflet.js mapping library
- Flask web framework community

## 📞 Support

For issues and questions:
- Create GitHub issue for bugs
- Check troubleshooting section
- Review log files for errors
- Verify configuration settings

---

**Version**: 2.0.0  
**Last Updated**: September 2025  
**Compatibility**: Python 3.8+, Modern browsers
