"""Manual dependency installer for Python 3.13 compatibility."""

import subprocess
import sys
import importlib

def install_package(package):
    """Install a single package with error handling."""
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package], 
                            capture_output=True, text=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install {package}: {e.stderr}")
        return False

def check_package(package_name):
    """Check if a package is already installed."""
    try:
        importlib.import_module(package_name)
        return True
    except ImportError:
        return False

def main():
    """Install dependencies one by one."""
    print("Installing dependencies for Python 3.13...")
    
    # Core dependencies that should work with Python 3.13
    dependencies = [
        'flask',
        'requests', 
        'numpy',
        'pandas',
        'matplotlib',
        'imageio',
        'python-dotenv',
        'python-dateutil'
    ]
    
    # Optional dependencies (may fail on Python 3.13)
    optional_dependencies = [
        'torch',
        'scikit-learn',
        'pytest'
    ]
    
    success_count = 0
    
    # Install core dependencies
    print("\nInstalling core dependencies...")
    for package in dependencies:
        module_name = package.replace('-', '_')
        if check_package(module_name):
            print(f"✓ {package} already installed")
            success_count += 1
        else:
            print(f"Installing {package}...")
            if install_package(package):
                print(f"✓ {package} installed successfully")
                success_count += 1
            else:
                print(f"❌ Failed to install {package}")
    
    # Try optional dependencies
    print("\nInstalling optional dependencies...")
    for package in optional_dependencies:
        module_name = package.replace('-', '_')
        if check_package(module_name):
            print(f"✓ {package} already installed")
        else:
            print(f"Trying to install {package}...")
            if install_package(package):
                print(f"✓ {package} installed successfully")
            else:
                print(f"⚠️  {package} failed to install (optional)")
    
    print(f"\nInstallation complete! {success_count}/{len(dependencies)} core dependencies installed.")
    
    if success_count >= len(dependencies):
        print("✅ All core dependencies installed. You can run the application!")
    else:
        print("❌ Some core dependencies failed. The application may not work properly.")

if __name__ == '__main__':
    main()
