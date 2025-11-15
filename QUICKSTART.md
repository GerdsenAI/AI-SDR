# AI-SDR Quick Start Guide

Get up and running with AI-SDR in 5 minutes!

## 🚀 Super Quick Start (Linux/macOS)

```bash
# 1. Clone repository
git clone https://github.com/yourusername/AI-SDR.git
cd AI-SDR

# 2. Run setup script (installs everything)
chmod +x setup.sh
./setup.sh

# 3. Activate virtual environment
source venv/bin/activate

# 4. (Optional) Install Ollama for AI features
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama2

# 5. Launch AI-SDR
python main.py
```

## 🪟 Windows Quick Start

```powershell
# 1. Install Python 3.10+ from python.org

# 2. Clone repository
git clone https://github.com/yourusername/AI-SDR.git
cd AI-SDR

# 3. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Install RTL-SDR drivers using Zadig (download from zadig.akeo.ie)

# 6. (Optional) Install LM Studio for AI features
# Download from lmstudio.ai

# 7. Launch AI-SDR
python main.py
```

## 🎛️ First-Time Usage

### Connect Your SDR

1. **Plug in** your RTL-SDR or other SDR device
2. In AI-SDR, click **"Connect SDR"**
3. You should see "✓ RTL-SDR connected"

### Try the Antenna Calculator

1. Go to **"Antenna Calculator"** tab
2. Enter **146.0** MHz (2m ham band)
3. Select **"Half-Wave Dipole"**
4. Click **"Calculate & Visualize"**
5. You'll see:
   - Visual diagram with measurements
   - Each element: ~38.5 inches
   - Total length: ~77 inches

### Setup AI Assistant (Optional but Cool!)

1. Install Ollama:
   ```bash
   # Linux/macOS
   curl -fsSL https://ollama.com/install.sh | sh
   ollama pull llama2

   # Start Ollama (runs automatically on install)
   ```

2. In AI-SDR:
   - Go to **"AI Assistant"** tab
   - API Base should be: `http://localhost:11434`
   - Click **"Connect & List Models"**
   - Select "llama2" from dropdown

3. Ask questions:
   - "What is 100.5 MHz used for?"
   - "Suggest antenna for 1090 MHz"

### Explore Spectrum

1. Go to **"SDR Control"** tab
2. Set **Center Frequency** to **100.0** MHz (FM radio)
3. Click a **Quick Preset** button
4. Watch the **spectrum analyzer** and **waterfall** update in real-time

## 🎯 Common Frequencies to Try

| Frequency | Service | Preset Button |
|-----------|---------|---------------|
| 100.0 MHz | FM Radio | FM Radio |
| 125.0 MHz | Aircraft | Aircraft |
| 162.5 MHz | Weather | Weather |
| 146.0 MHz | 2m Ham | 2m Ham |
| 440.0 MHz | 70cm Ham | 70cm Ham |
| 1090 MHz | ADS-B (aircraft tracking) | ADS-B |

## ⚙️ Settings to Tweak

### FFT Settings (Settings Tab)
- **FFT Size**: 2048 (good default), higher = more detail
- **Window**: Hann (good default)
- **Averaging**: 3 (reduces noise)

### Waterfall
- **Color Map**: viridis (default), try "plasma" or "turbo"
- **Dynamic Range**: Adjust slider for better contrast

### Gain
- **Auto Gain**: Start with this checked
- **Manual**: Uncheck and adjust slider if signals too weak/strong

## 🆘 Troubleshooting

### "No SDR devices detected"
- **Linux**: Make sure rtl-sdr is installed: `sudo apt install rtl-sdr`
- **Windows**: Install Zadig drivers
- **All**: Try unplugging and replugging SDR dongle

### "LLM Connection Failed"
- Make sure Ollama is running: `systemctl status ollama` (Linux)
- Check API address: `http://localhost:11434` for Ollama
- For LM Studio: Check port in LM Studio settings (usually 1234)

### "No signals visible"
- Try different frequency (FM radio: 88-108 MHz is always active)
- Check gain settings (try manual gain at 30-40 dB)
- Make sure antenna is connected

### Slow Performance
- Reduce FFT size (Settings → FFT Size → 1024 or 512)
- Reduce waterfall history (Settings → 100 lines)
- Close other programs using GPU/CPU

## 📚 Learn More

- **README.md** - Full documentation
- **UI Tour** - Explore all tabs and features
- **Antenna Calculator** - Try different antenna types
- **AI Assistant** - Ask about radio concepts

## 🎓 Next Steps

1. **Record signals** (coming soon)
2. **Decode protocols** (future feature)
3. **Build antennas** from calculator specs
4. **Share your creations** with the community

---

**Need help?** Open an issue on GitHub!

**Enjoy AI-SDR!** 📡🤖
