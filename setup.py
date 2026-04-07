"""Setup script for the Enhanced Wildfire Simulation application."""

import os
import sys
import subprocess
from pathlib import Path

def create_directories():
    """Create necessary directories for the application."""
    directories = [
        'data/output',
        'logs',
        'models',
        'tests'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"SUCCESS: Created directory: {directory}")

def setup_environment():
    """Set up environment file if it doesn't exist."""
    env_example = Path('.env.example')
    env_file = Path('.env')
    
    if not env_file.exists() and env_example.exists():
        import shutil
        shutil.copy(env_example, env_file)
        print("SUCCESS: Created .env file from template")
        print("WARNING: Please edit .env file with your API keys")
    elif env_file.exists():
        print("SUCCESS: .env file already exists")
    else:
        print("ERROR: .env.example not found")

def install_dependencies():
    """Install Python dependencies."""
    # Try minimal requirements first for Python 3.13 compatibility
    requirements_files = ['requirements-minimal.txt', 'requirements.txt']
    
    for req_file in requirements_files:
        if Path(req_file).exists():
            try:
                print(f"Trying to install from {req_file}...")
                subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req_file])
                print("SUCCESS: Dependencies installed successfully")
                return True
            except subprocess.CalledProcessError as e:
                print(f"ERROR: Failed to install from {req_file}: {e}")
                continue
    
    print("ERROR: Failed to install dependencies from any requirements file")
    return False

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("ERROR: Python 3.8+ is required")
        return False
    print(f"SUCCESS: Python {sys.version_info.major}.{sys.version_info.minor} is compatible")
    return True

def main():
    """Main setup function."""
    print("Enhanced Wildfire Simulation Setup")
    print("=" * 40)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Setup environment
    setup_environment()
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    print("\n" + "=" * 40)
    print("SUCCESS: Setup completed successfully!")
    print("\nNext steps:")
    print("1. Edit .env file with your API keys")
    print("2. Run: python app.py")
    print("3. Open: http://localhost:5000")

if __name__ == '__main__':
    main()
