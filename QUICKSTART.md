# Quick Start Guide - AD-SDR

Get up and running with AD-SDR in 5 minutes!

## Prerequisites

- Python 3.8+
- RTL-SDR USB dongle
- macOS or Linux

## Installation

### 1. Install RTL-SDR Drivers

**macOS:**
```bash
brew install librtlsdr
```

**Ubuntu/Debian:**
```bash
sudo apt-get install rtl-sdr librtlsdr-dev
```

### 2. Clone and Setup

```bash
# Clone repository
git clone https://github.com/GerdsenAI/AD-SDR.git
cd AD-SDR

# Install Python dependencies
pip install -r requirements.txt

# Create required directories
sudo mkdir -p /opt/ai-sdr/logs
sudo mkdir -p /opt/ai-sdr/recordings
sudo chown -R $USER /opt/ai-sdr
```

### 3. Test Your Hardware

```bash
# Test RTL-SDR connection
rtl_test
# Press Ctrl+C after a few seconds if you see data
```

## Quick Usage

### Option 1: Web Interface (Recommended)

```bash
# Start the web server
python3 app.py

# Open browser to:
# http://localhost:5000
```

**Features:**
- Visual frequency control
- Signal strength monitoring
- Natural language commands
- Recording capabilities

### Option 2: Police Scanner

```bash
# Listen to local emergency services
python3 scanner.py scott      # Scott Police
python3 scanner.py fire       # Fire Department
python3 scanner.py weather    # NOAA Weather
```

### Option 3: Web Audio Streaming

```bash
# Start streaming server
python3 stream_server.py

# Open browser to:
# http://localhost:8080
```

## Try These Commands

In the web interface, try these natural language commands:

```
"Tune to 100.1 FM"
"Scan from 88 to 108"
"Police scanner"
"What's the status?"
"Set gain to 30"
"Record for 10 seconds"
```

## Troubleshooting

### Device Not Found
```bash
# Check if device is connected
lsusb | grep Realtek

# Try with sudo
sudo rtl_test
```

### Permission Denied (Linux)
```bash
# Add udev rules (Ubuntu/Debian)
sudo cp /usr/share/doc/rtl-sdr/rtl-sdr.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
# Unplug and replug device
```

### No Audio Output
- Check system volume
- Try different frequency
- Use "gain auto" command
- Check antenna connection

## Next Steps

- Read full [README.md](README.md) for detailed features
- Check [CONTRIBUTING.md](CONTRIBUTING.md) to contribute
- Run tests: `python -m pytest test_*.py -v`
- View logs: `tail -f /opt/ai-sdr/logs/app.log`

## Common Frequencies

### FM Radio
- 88.0 - 108.0 MHz

### Aircraft
- 118.0 - 137.0 MHz (AM mode)

### NOAA Weather
- 162.400, 162.425, 162.450, 162.475, 162.500, 162.525, 162.550 MHz

### Lafayette Emergency (if in Lafayette, LA)
- Scott Police: 155.025 MHz
- Fire Dept: 154.220 MHz
- Weather: 162.475 MHz

## Getting Help

- **Issues**: [GitHub Issues](https://github.com/GerdsenAI/AD-SDR/issues)
- **Questions**: Open an issue with "question" label
- **Bugs**: Open an issue with "bug" label

## Safety & Legal

⚠️ **Important**: 
- Only receive, never transmit without proper license
- Check local laws regarding frequency monitoring
- Some frequencies may be encrypted or restricted

---

**Ready to explore the RF spectrum!** 🎉📻
