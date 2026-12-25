# AI-SDR: Intelligent Software Defined Radio

[![License](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)

**A comprehensive, AI-enhanced Software Defined Radio application that runs entirely locally on your computer.**

AI-SDR is a powerful desktop application that combines traditional SDR functionality with modern AI capabilities, providing an intelligent interface for radio signal analysis, antenna design, and spectrum exploration—all without requiring internet connectivity or cloud services.

---

## ✨ Key Features

### 🎛️ Core SDR Functionality
- **Real-time Spectrum Analyzer** with adjustable FFT size and windowing
- **Waterfall Display** with customizable color maps and dynamic range
- **Multi-Device Support** via SoapySDR (RTL-SDR, HackRF, LimeSDR, USRP, etc.)
- **Wide Frequency Coverage**: DC to 6 GHz (hardware-dependent)
- **Adjustable Sample Rates**: 250 kHz to 2.56 MHz+
- **Auto and Manual Gain Control**
- **Signal Strength Monitoring** (RSSI, SNR estimation)

### 📡 Demodulation Modes
- **AM** (Amplitude Modulation)
- **FM/WFM** (Narrow/Wide FM with de-emphasis)
- **NFM** (Narrowband FM)
- **SSB** (USB/LSB - Single Sideband)
- **CW** (Morse Code with BFO)
- Extensible plugin architecture for custom modes

### 📐 Antenna Calculator with Visual Display ⭐
**The most requested feature!**

- **Calculate optimal antenna dimensions** for any frequency
- **Interactive Visual Diagrams** showing:
  - Antenna geometry with precise measurements
  - Feedpoint locations
  - Radiation patterns
  - Construction details
- **Antenna Types Supported**:
  - Half-Wave Dipole
  - Quarter-Wave Monopole (Ground Plane)
  - Yagi (3, 5, 7+ elements)
  - J-Pole
  - Full-Wave Loop
- **Automatic Recommendations**:
  - Wire gauge (AWG) based on frequency and power
  - Frequency band identification
  - Impedance and gain specifications
  - Construction materials
- **Units**: Meters, feet, and inches displayed simultaneously
- **Velocity Factor**: Customizable for different wire types

### 🤖 Local AI Integration
**All AI processing runs locally—no cloud, no telemetry, 100% private!**

- **Configurable LLM Providers**:
  - **Ollama** (recommended for ease of use)
  - **vLLM** (high-performance inference)
  - **LM Studio** (user-friendly GUI for models)
  - **Any OpenAI-compatible API**
- **IP:Port Configuration**: Point to your local LLM server
- **Model Selection**: Browse and select from available models
- **AI Capabilities**:
  - Natural language queries about signals and frequencies
  - Explain frequency bands and protocols
  - Suggest optimal antennas for specific frequencies
  - Decode and transcribe signals (with proper models)
  - Provide radio education and tutorials
  - Signal classification assistance

### 📊 Signal Processing
- **FFT Options**: 256 to 8192 bins
- **Window Functions**: Hann, Hamming, Blackman, Bartlett
- **FFT Averaging**: Reduce noise with averaging (1-20 frames)
- **Peak Detection**: Automatic signal peak identification
- **Bandpass/Lowpass/Highpass Filtering**
- **Waterfall History**: Up to 500 lines

### 🎨 User Interface
- **Modern Dark Theme** (light theme available)
- **Tabbed Interface**:
  1. **SDR Control** - Main spectrum/waterfall with controls
  2. **Antenna Calculator** - Design and visualize antennas
  3. **AI Assistant** - Chat with local LLM about radio topics
  4. **Settings** - Configure FFT, waterfall, and appearance
- **Quick Presets** for common frequencies:
  - FM Radio (88-108 MHz)
  - Aircraft (118-137 MHz)
  - Weather (162.4-162.55 MHz)
  - 2m Ham (144-148 MHz)
  - 70cm Ham (420-450 MHz)
  - ADS-B (1090 MHz)
- **Keyboard Shortcuts** for efficient operation
- **Cross-Platform** (Windows, macOS, Linux)

### 🔒 Security & Privacy
- **100% Local Operation** - No internet required after setup
- **No Telemetry** - Your data stays on your machine
- **No Cloud APIs** - All AI runs on your hardware
- **Open Source** - Audit the code yourself (GPL-3.0)
- **Localhost by default** - `app.py` and `stream_server.py` bind `127.0.0.1` unless you override the host
- **Control API auth** - mutating `/api` POST routes require `AI_SDR_API_TOKEN` when the server is reachable beyond loopback

#### Web control API (LAN / remote)

`python app.py` and `python stream_server.py` listen on **127.0.0.1** by default. Health and read-only status routes stay unauthenticated. Radio-control POST routes require a token when `AI_SDR_API_TOKEN` is set, and reject non-local clients when it is not. Binding beyond loopback without a token fails closed at startup.

| Variable / flag | Purpose | Default |
|---|---|---|
| `AI_SDR_BIND` / `--host` | Listen address (`AI_SDR_HOST` is an alias) | `127.0.0.1` |
| `AI_SDR_PORT` / `--port` | Listen port | `5000` (`app.py`), `8000` (`stream_server.py`) |
| `AI_SDR_CORS_ORIGINS` | Comma-separated CORS allowlist | `http://127.0.0.1:5000`, `http://localhost:5000`, `http://127.0.0.1:8000`, `http://localhost:8000` |
| `AI_SDR_API_TOKEN` | Shared secret for mutating POST routes (`Authorization: Bearer <token>` or `X-API-Token`) | unset (loopback-only POSTs allowed) |
| `AI_SDR_PUBLIC_HOST` | Hostname printed in stream URLs (`stream_server.py`, `network_audio.sh`) | `127.0.0.1` when the bind address is unspecified |

Example LAN listen (token required):

```bash
export AI_SDR_BIND=0.0.0.0
export AI_SDR_API_TOKEN='replace-with-a-long-random-token'
export AI_SDR_CORS_ORIGINS='http://192.168.1.10:5000'
export AI_SDR_PUBLIC_HOST=192.168.1.10
python app.py
```

`network_audio.sh` also honors `AI_SDR_BIND` (VLC listen address, default `127.0.0.1`) and `AI_SDR_PUBLIC_HOST` (printed URL). Pass a public hostname as the optional third argument if you prefer not to set the env var.

---

## 🚀 Installation

### Quick Install (Pre-built Binaries)

Download the latest release for your platform:

**[📥 Download Latest Release](https://github.com/GerdsenAI/AI-SDR/releases/latest)**

#### Windows
1. Download `AI-SDR-v1.1.0-Setup.exe`
2. Run the installer
3. Launch from Start Menu or Desktop shortcut

#### macOS
1. Download `AI-SDR-v1.1.0-macOS.dmg`
2. Open the DMG and drag AI-SDR to Applications
3. Launch from Applications folder
4. (First time) Right-click → Open to bypass Gatekeeper

#### Linux
1. Download `AI-SDR-v1.1.0-Linux.tar.gz`
2. Extract: `tar -xzf AI-SDR-v1.1.0-Linux.tar.gz`
3. Run: `cd AI-SDR && ./AI-SDR`

### Install from Source

#### Prerequisites

**Hardware:**
- **SDR Device**: RTL-SDR (e.g., NooElec NESDR Nano 3), HackRF, LimeSDR, or any SoapySDR-compatible device
- **CPU**: Multi-core processor recommended for AI (Intel i5/Ryzen 5 or better)
- **RAM**: 8 GB minimum, 16 GB recommended
- **GPU** (optional): NVIDIA/AMD GPU for accelerated AI inference

**Software:**
- **Python**: 3.10 or newer
- **Operating System**: Windows 10/11, macOS 11+, or Linux (Ubuntu 20.04+, Fedora, etc.)

### Step 1: Install System Dependencies

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install -y python3-pip python3-venv librtlsdr-dev \
    libsoapysdr-dev soapysdr-tools soapysdr-module-rtlsdr \
    portaudio19-dev python3-pyqt6 libqt6widgets6
```

#### macOS (with Homebrew)
```bash
brew install python@3.10 rtl-sdr soapysdr portaudio qt6
brew install --cask mambaforge  # For conda (optional)
```

#### Windows
1. Install **Python 3.10+** from [python.org](https://python.org)
2. Download **rtl-sdr** drivers: [Zadig](https://zadig.akeo.ie/)
3. Install **SoapySDR** from [GitHub releases](https://github.com/pothosware/SoapySDR/releases)

### Step 2: Clone Repository
```bash
git clone https://github.com/yourusername/AI-SDR.git
cd AI-SDR
```

### Step 3: Create Virtual Environment (Recommended)
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 4: Install Python Dependencies
```bash
pip install -r requirements.txt
```

**Note**: Some packages may require compilation. If you encounter issues:
- **PyAudio**: Install system portaudio first
- **SoapySDR**: May need `pip install git+https://github.com/pothosware/SoapySDR.git#subdirectory=python`

### Step 5: Install Local LLM (Choose One)

#### Option A: Ollama (Easiest)
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model (e.g., llama2, mistral, phi)
ollama pull llama2
```
Ollama runs on `http://localhost:11434` by default.

#### Option B: LM Studio
1. Download from [lmstudio.ai](https://lmstudio.ai)
2. Load a model (GGUF format recommended)
3. Start local server (default: `http://localhost:1234`)

#### Option C: vLLM
```bash
pip install vllm
vllm serve mistralai/Mistral-7B-Instruct-v0.2 --port 8000
```

### Step 6: Run AI-SDR
```bash
python main.py
```

---

## 📖 Usage Guide

### First-Time Setup

1. **Connect SDR Device**
   - Plug in your RTL-SDR or other SDR hardware
   - Click **"Connect SDR"** in the application
   - Device info will appear once connected

2. **Configure LLM (Optional but Recommended)**
   - Go to **"AI Assistant"** tab
   - Enter your LLM provider's **IP:Port** (e.g., `http://localhost:11434` for Ollama)
   - Click **"Connect & List Models"**
   - Select your preferred model from the dropdown

3. **Start Receiving**
   - Adjust **Center Frequency** to tune to a signal
   - Use **Quick Presets** or enter frequency manually
   - Observe spectrum analyzer and waterfall display

### Using the Antenna Calculator

1. Go to **"Antenna Calculator"** tab
2. Enter your desired **Frequency in MHz**
3. Select **Antenna Type** (e.g., Half-Wave Dipole)
4. Click **"Calculate & Visualize"**
5. **Results show**:
   - Visual diagram with dimensions
   - Total length in meters, feet, and inches
   - Element-by-element measurements
   - Wire gauge recommendation
   - Impedance, gain, and beamwidth
   - Construction instructions

**Example**: For 146 MHz (2m ham band):
- **Dipole**: Each element is ~38.5 inches (19.25" × 2)
- **Wire**: 14 AWG copper recommended
- **Impedance**: 73Ω (perfect for 50Ω coax with balun)

### Asking the AI Assistant

**Example Questions**:
- _"What is 100.5 MHz used for?"_ → AI explains it's FM radio
- _"Suggest the best antenna for 1090 MHz"_ → AI recommends collinear or patch antenna for ADS-B
- _"How do I decode this signal?"_ → AI provides guidance based on characteristics
- _"What's the difference between AM and FM?"_ → Educational explanation

**Tips**:
- Select appropriate model for your query (larger models = better responses but slower)
- Use "Explain Current Frequency" button for quick context
- Chat history is maintained during session

### Spectrum Analysis

- **Zoom**: Scroll wheel on spectrum plot
- **Pan**: Click and drag on spectrum
- **Peak Detection**: Automatically highlights strongest signal
- **Waterfall Settings**: Adjust dynamic range slider for better contrast
- **Color Maps**: Choose from viridis, plasma, inferno, magma, turbo, jet

### Recording Signals

*Feature coming soon - designed for future implementation*

---

## 🔧 Configuration

Configuration is stored in `config/user_config.yaml` and can be edited manually or via the Settings tab.

### Key Settings

```yaml
sdr:
  device: rtlsdr
  sample_rate: 2048000
  gain: auto

ai:
  llm:
    api_base: "http://localhost:11434"
    default_model: "llama2"
    temperature: 0.7

ui:
  theme: dark
  window:
    width: 1400
    height: 900

signal_processing:
  fft:
    size: 2048
    window: hann
    averaging: 3

  waterfall:
    history_size: 500
    color_map: viridis
    dynamic_range: 80
```

---

## 🧩 Architecture

### Project Structure
```
AI-SDR/
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── README.md               # This file
│
├── core/                   # SDR & signal processing
│   ├── sdr_interface.py    # Hardware abstraction (SoapySDR, RTL-SDR)
│   └── signal_processor.py # FFT, demodulation, DSP
│
├── ai/                     # AI integration
│   └── llm_interface.py    # LLM providers (Ollama, vLLM, LM Studio)
│
├── ui/                     # PyQt6 user interface
│   ├── main_window.py      # Main application window
│   ├── spectrum_widget.py  # Spectrum analyzer & waterfall
│   └── antenna_widget.py   # Antenna calculator with visuals
│
├── utils/                  # Utilities
│   ├── config_manager.py   # Configuration management
│   └── antenna_calculator.py # Antenna math and formulas
│
├── config/                 # Configuration files
│   ├── default_config.yaml
│   └── user_config.yaml
│
├── models/                 # Local AI models storage
├── database/               # Signal logs (future)
├── recordings/             # IQ recordings (future)
└── logs/                   # Application logs
```

---

## 🎯 Hardware Compatibility

### Tested Devices
- ✅ **RTL-SDR** (RTL2832U-based dongles)
  - NooElec NESDR Nano 3 (R820T2 tuner)
  - Generic RTL-SDR V3
  - Frequency: 25 MHz - 1.75 GHz
- ✅ **HackRF One**
  - Frequency: 1 MHz - 6 GHz
  - Full-duplex (transmit/receive)*
- ✅ **LimeSDR**
- ✅ **USRP** (via SoapySDR)

*Note: This software is receive-only by design. Transmit capabilities require additional licensing and legal compliance.*

### SDR Recommendations by Use Case

| Use Case | Recommended Hardware | Frequency Range |
|----------|---------------------|----------------|
| FM Radio, ADS-B, Weather | RTL-SDR (~$25) | 25 MHz - 1.75 GHz |
| Ham Radio (VHF/UHF) | RTL-SDR or HackRF | 50 MHz - 1.3 GHz |
| HF Reception | HackRF or USRP | 1 MHz - 30 MHz |
| Wideband Scanning | HackRF One | 1 MHz - 6 GHz |

---

## 🤝 Contributing

Contributions are welcome! This is an open-source project licensed under GPL-3.0.

### How to Contribute
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Areas for Contribution
- 🔌 **Plugin System**: Implement custom demodulators
- 🎨 **Themes**: Design new UI themes
- 📡 **Protocol Decoders**: Add APRS, POCSAG, DMR, P25, etc.
- 🧠 **AI Models**: Optimize signal classification models
- 📚 **Documentation**: Improve guides and tutorials
- 🌍 **Localization**: Translate to other languages

---

## 📝 License

This project is licensed under the **GNU General Public License v3.0** (GPL-3.0).

See the [LICENSE](LICENSE) file for the full GPL-3.0 terms. GitHub's license detection uses that file (SPDX: `GPL-3.0`).

**Key Points**:
- ✅ Free to use, modify, and distribute
- ✅ Source code must remain open
- ✅ Derivatives must use GPL-3.0
- ❌ No warranty provided

---

## 🙏 Acknowledgments

### Technologies Used
- **PyQt6** - Cross-platform GUI framework
- **PyQtGraph** - Fast real-time plotting
- **SoapySDR** - SDR hardware abstraction
- **NumPy/SciPy** - Scientific computing and DSP
- **Ollama** - Easy local LLM deployment

### Inspired By
- GNU Radio
- SDR#
- GQRX
- CubicSDR

### Community
- RTL-SDR.com community
- /r/RTLSDR subreddit
- Amateur Radio operators worldwide

---

## 📞 Support & Contact

- **Issues**: [GitHub Issues](https://github.com/yourusername/AI-SDR/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/AI-SDR/discussions)
- **Email**: support@ai-sdr.example.com

---

## 🗺️ Roadmap

### Version 1.1 (Planned)
- [ ] Audio output and recording
- [ ] Signal recording to IQ files
- [ ] Database for signal logging
- [ ] Plugin system implementation
- [ ] Constellation diagram for digital modes

### Version 1.2 (Future)
- [ ] Protocol decoders (APRS, POCSAG, ADS-B)
- [ ] Remote SDR support (RTL-TCP, SpyServer)
- [ ] Advanced AI signal classification
- [ ] Multi-SDR support (simultaneous devices)
- [ ] Mobile app (Android/iOS)

---

## 📸 Screenshots

### Main Window - Spectrum Analyzer & Waterfall
*Real-time FFT spectrum analyzer with waterfall display. Adjust FFT size, windowing, and dynamic range. Peak detection automatically highlights strongest signals.*

### Antenna Calculator with Visual Diagrams
*Calculate optimal antenna dimensions for any frequency. Visual diagrams show exact measurements, feedpoint locations, and construction details. Supports dipole, monopole, Yagi, J-Pole, and loop antennas.*

### AI Assistant - Natural Language SDR Control
*Chat with local LLM about frequencies, signals, and radio concepts. Ask for antenna recommendations, band explanations, or signal identification—all processed locally on your machine.*

### Settings - Customize Your Experience
*Configure FFT parameters, waterfall color maps, LLM provider settings, and UI theme. All settings persist between sessions.*

---

## ⚖️ Legal & Compliance

**Important**: This software is designed for **receive-only** operation in most configurations.

- **Know Your Local Laws**: Radio spectrum use is regulated differently worldwide
- **Licensed Frequencies**: Some frequencies require amateur radio licenses to transmit
- **Privacy**: Respect privacy laws when monitoring communications
- **Encryption**: Do not attempt to decode encrypted government/military signals
- **Transmit**: Transmitting without proper licensing is illegal in most jurisdictions

**This software is provided for educational and legal hobbyist use only.**

---

## 🧪 Development

### Running Tests
```bash
pytest tests/
```

### Building Standalone Executables

AI-SDR includes build scripts for creating distributable installers:

#### Windows
```batch
cd build_scripts
build_windows.bat
```
Creates: `dist/AI-SDR-1.1.0-Setup.exe` (Inno Setup installer)

#### macOS
```bash
cd build_scripts
./build_macos.sh
```
Creates: `dist/AI-SDR-1.1.0-macOS.dmg` (Disk image installer)

#### Linux
```bash
pyinstaller AI-SDR.spec --clean --noconfirm
cd dist && tar -czf AI-SDR-1.1.0-Linux.tar.gz AI-SDR
```
Creates: `dist/AI-SDR-1.1.0-Linux.tar.gz` (Portable archive)

See `build_scripts/README.md` for detailed build instructions and options.

### Creating a Release

```bash
cd build_scripts
./create_release.sh 1.1.0
```

This script will:
1. Update version numbers in all files
2. Commit changes
3. Create and push a version tag
4. Trigger GitHub Actions to build for all platforms
5. Automatically create a GitHub release with binaries

### Code Style
- Follow PEP 8
- Use type hints where possible
- Document all public functions

---

**Made with ❤️ by the AI-SDR Community**

**Star ⭐ this repo if you find it useful!**
