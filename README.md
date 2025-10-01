# AD-SDR - AI-Driven Software-Defined Radio

An intelligent software-defined radio (SDR) controller with natural language processing capabilities, web interface, and real-time audio streaming. Control your RTL-SDR device using simple voice commands or a modern web UI.

![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## 🌟 Features

### Core Functionality
- **Natural Language Processing**: Control your SDR using plain English commands
  - "Tune to 100.1 FM"
  - "Scan from 88 to 108 MHz"
  - "Start police scanner"
- **Web Interface**: Modern, responsive Flask-based web UI
- **Real-time Audio Streaming**: Stream demodulated audio directly to your browser
- **Signal Monitoring**: Real-time signal strength monitoring and visualization
- **Frequency Presets**: Quick access to common frequency bands (FM radio, aircraft, marine, weather, emergency services)
- **Recording Capabilities**: Capture and save SDR signals

### Specialized Features
- **AI Station Finder**: Automatically discover local radio stations by ZIP code
  - FM/AM broadcast stations
  - Emergency services (police, fire, EMS)
  - Aviation frequencies (tower, ATIS, approach)
  - NOAA weather radio channels
  - Location-aware frequency recommendations
- **Police Scanner Mode**: Pre-configured for Lafayette emergency frequencies
  - Police dispatch channels
  - Fire department frequencies
  - Sheriff and emergency operations
  - NOAA weather radio
- **AI-Powered Command Processing**: Intelligent parsing of user commands
- **Multi-threaded Operation**: Non-blocking signal processing and streaming
- **Environment-Based Configuration**: Easy setup with `.env` files

## 📋 Requirements

### Hardware
- RTL-SDR compatible USB dongle (RTL2832U chipset)
- Antenna appropriate for your frequency range of interest

### Software Dependencies
- Python 3.8 or higher
- RTL-SDR drivers and tools
- Flask web framework
- pyrtlsdr library

## 🚀 Installation

### 1. Install RTL-SDR Drivers

**macOS:**
```bash
brew install librtlsdr
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install rtl-sdr librtlsdr-dev
```

**Linux (Fedora/RHEL):**
```bash
sudo dnf install rtl-sdr
```

### 2. Clone the Repository
```bash
git clone https://github.com/GerdsenAI/AD-SDR.git
cd AD-SDR
```

### 3. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure the Application
Copy the example environment file and customize for your system:
```bash
cp .env.example .env
```

Edit `.env` to configure:
- **Base Directory**: Where logs and recordings are stored (default: `/opt/ai-sdr`)
- **Network Settings**: Flask host/port, streaming IP and port
- **SDR Hardware**: Default frequency, sample rate, gain settings
- **Location**: Default ZIP code for AI station finder
- **API Keys**: OpenAI or Anthropic API keys for enhanced AI features
- **Feature Flags**: Enable/disable AI station finder, recording, streaming

Example `.env`:
```bash
# Application Settings
BASE_DIR=/opt/ai-sdr
FLASK_HOST=0.0.0.0
FLASK_PORT=5000

# Your location for station finder
DEFAULT_ZIP_CODE=70508

# Optional: AI API keys for enhanced station finding
OPENAI_API_KEY=your_key_here
```

### 5. Test Your RTL-SDR Device
```bash
rtl_test
```
Press Ctrl+C to stop. If you see sample data, your device is working correctly.

## 💻 Usage

### Web Interface
Start the Flask web server:
```bash
python3 app.py
```
Then open your browser to: `http://localhost:5000`

### Police Scanner Mode
Listen to local emergency services:
```bash
python3 scanner.py scott          # Scott Police Dispatch
python3 scanner.py fire           # Fire Department
python3 scanner.py sheriff        # Parish Sheriff
python3 scanner.py weather        # NOAA Weather Radio
```

Available scanner presets:
- `scott` - Scott Police Dispatch (155.025 MHz)
- `fire` - Fire Department Paging (154.220 MHz)
- `carencro` - Carencro VFD (154.085 MHz)
- `sheriff` - Parish Sheriff 800MHz (854.9625 MHz)
- `lafayette_pd` - Lafayette Police (855.2125 MHz)
- `lafayette_fd` - Lafayette Fire (855.4625 MHz)
- `ul_police` - UL Lafayette Police (866.5125 MHz)
- `emergency` - Emergency Operations (866.0125 MHz)
- `weather` - NOAA Weather Radio (162.475 MHz)

### Audio Streaming Server
Start the standalone streaming server:
```bash
python3 stream_server.py
```
Open `http://localhost:8080` to listen via browser.

### Direct SDR Control
```bash
# Start network audio streaming
./network_audio.sh

# Use the SDR manager script
./sdr-manager.sh
```

## 🎯 Natural Language Commands

The AI processor understands various command formats:

### Frequency Tuning
- "Tune to 100.1 MHz"
- "Set frequency to 433.92"
- "Go to 162.475"

### Scanning
- "Scan from 88 to 108 MHz"
- "Search between 144 and 148"

### Presets
- "FM radio"
- "Aircraft band"
- "Weather radio"
- "Police scanner"

### Control
- "Set gain to 30"
- "Record for 60 seconds"
- "What's the current frequency?"

## 🏗️ Project Structure

```
AD-SDR/
├── app.py                 # Main Flask web application
├── sdr_controller.py      # RTL-SDR hardware interface
├── ai_processor.py        # Natural language command processor
├── scanner.py             # Police/emergency scanner
├── stream_server.py       # Audio streaming server
├── templates/             # HTML templates
│   └── index.html        # Web UI
├── audio_stream.sh       # Audio streaming helper script
├── network_audio.sh      # Network audio setup script
├── sdr-manager.sh        # SDR management script
└── README.md             # This file
```

## 🔧 Configuration

### Frequency Presets
Edit the `FREQUENCY_PRESETS` dictionary in `sdr_controller.py` to customize frequency presets:
```python
FREQUENCY_PRESETS = {
    'custom_name': {
        'freq': 123.456,  # MHz
        'mode': 'FM',
        'description': 'My Custom Frequency'
    }
}
```

### Sample Rate and Gain
Adjust in `sdr_controller.py`:
```python
self.sample_rate = 2.048e6  # 2.048 MHz
self.gain = 'auto'          # or specific value (0-50)
```

## 🐛 Troubleshooting

### RTL-SDR Not Detected
```bash
# Check if device is connected
lsusb | grep Realtek

# Check for driver conflicts
sudo rmmod dvb_usb_rtl28xxu  # Linux only
```

### Permission Denied
**Linux:** Add udev rules:
```bash
sudo cp /path/to/rtl-sdr.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
```

### No Audio Output
- Check system audio settings
- Verify demodulation mode matches signal type
- Adjust gain settings (try `auto` first)
- Ensure correct frequency and no offset errors

### High CPU Usage
- Reduce sample rate
- Lower web interface refresh rate
- Disable unnecessary features

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes:
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚖️ Legal Notice

**Important**: Always comply with local laws and regulations when using SDR equipment:
- Some frequencies require licenses to transmit
- Receiving certain frequencies may be restricted in your jurisdiction
- Emergency service frequencies are typically legal to monitor but encryption may apply
- Never transmit on frequencies you're not licensed for
- Respect privacy laws

## 🙏 Acknowledgments

- RTL-SDR project and community
- Flask framework
- pyrtlsdr library maintainers
- Open-source SDR community

## 📧 Contact

**Project**: [AD-SDR](https://github.com/GerdsenAI/AD-SDR)  
**Author**: GerdsenAI

---

**Disclaimer**: This software is provided for educational and legal monitoring purposes only. Users are responsible for compliance with all applicable laws and regulations in their jurisdiction.
