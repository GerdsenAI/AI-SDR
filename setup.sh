#!/bin/bash
# AI-SDR Setup Script for Linux/macOS
# Installs dependencies and sets up the application

set -e

echo "=================================="
echo "AI-SDR Setup Script"
echo "=================================="
echo ""

# Check Python version
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $PYTHON_VERSION"

REQUIRED_VERSION="3.10"
if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "Error: Python 3.10 or higher is required"
    exit 1
fi

# Detect OS
OS="$(uname -s)"
case "${OS}" in
    Linux*)     MACHINE=Linux;;
    Darwin*)    MACHINE=Mac;;
    *)          MACHINE="UNKNOWN:${OS}"
esac

echo "Detected OS: $MACHINE"
echo ""

# Install system dependencies
echo "Installing system dependencies..."
if [ "$MACHINE" == "Linux" ]; then
    # Detect Linux distribution
    if [ -f /etc/debian_version ]; then
        echo "Detected Debian/Ubuntu"
        sudo apt update
        sudo apt install -y python3-pip python3-venv librtlsdr-dev \
            libsoapysdr-dev soapysdr-tools soapysdr-module-rtlsdr \
            portaudio19-dev python3-pyqt6 libqt6widgets6
    elif [ -f /etc/fedora-release ]; then
        echo "Detected Fedora"
        sudo dnf install -y python3-pip rtl-sdr-devel soapysdr-devel \
            portaudio-devel python3-qt6
    else
        echo "Warning: Unknown Linux distribution. Please install dependencies manually."
    fi
elif [ "$MACHINE" == "Mac" ]; then
    echo "Installing via Homebrew..."
    if ! command -v brew &> /dev/null; then
        echo "Error: Homebrew not found. Please install from https://brew.sh"
        exit 1
    fi
    brew install python@3.10 rtl-sdr soapysdr portaudio qt6
fi

echo ""
echo "Creating virtual environment..."
python3 -m venv venv

echo "Activating virtual environment..."
source venv/bin/activate

echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "=================================="
echo "Setup Complete!"
echo "=================================="
echo ""
echo "Next steps:"
echo "1. Activate virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. (Optional) Install Ollama for local LLM:"
echo "   curl -fsSL https://ollama.com/install.sh | sh"
echo "   ollama pull llama2"
echo ""
echo "3. Run AI-SDR:"
echo "   python main.py"
echo ""
echo "For more information, see README.md"
echo ""
