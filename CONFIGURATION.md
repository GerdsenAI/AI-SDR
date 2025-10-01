# Configuration Guide for AD-SDR

This guide explains how to configure the AD-SDR application using environment variables.

## Quick Start

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your preferred text editor:
   ```bash
   nano .env
   ```

3. Customize the settings (see sections below)

4. Start the application:
   ```bash
   python3 app.py
   ```

## Configuration Sections

### Application Settings

```bash
# Base directory for logs and recordings
BASE_DIR=/opt/ai-sdr

# Debug mode (true/false)
DEBUG=false

# Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL=INFO
```

**BASE_DIR**: All application data (logs, recordings) will be stored here. The application will create subdirectories:
- `logs/` - Application log files
- `recordings/` - Recorded SDR signals

### Flask Web Server

```bash
# Flask server settings
FLASK_HOST=0.0.0.0
FLASK_PORT=5000

# CORS allowed origins (comma-separated)
CORS_ORIGINS=*
```

**FLASK_HOST**: 
- `0.0.0.0` - Listen on all network interfaces (recommended for network access)
- `127.0.0.1` - Listen only on localhost (more secure, local-only access)

**FLASK_PORT**: The port the web interface will be available on (default: 5000)

### Audio Streaming

```bash
# Audio streaming settings
STREAM_IP=10.69.7.100
STREAM_PORT=8000
STREAM_HOST=0.0.0.0
```

**STREAM_IP**: The IP address clients should connect to for audio streaming. This should be:
- Your server's LAN IP if streaming to local network devices
- `127.0.0.1` if streaming only to localhost

**STREAM_PORT**: Port for the audio streaming server (default: 8000)

### SDR Hardware Configuration

```bash
# RTL-SDR hardware settings
DEFAULT_FREQUENCY=100.0      # MHz
DEFAULT_SAMPLE_RATE=2.048    # MHz (1.024, 1.536, 1.92, 2.048, 2.4, 2.56, 2.88, 3.2)
DEFAULT_GAIN=auto            # auto or value 0-50

# Audio demodulation
AUDIO_DEMOD_MODE=wbfm        # wbfm, fm, am, usb, lsb
AUDIO_SAMPLE_RATE=48000      # Hz
```

**DEFAULT_FREQUENCY**: Starting frequency when the SDR connects (in MHz)

**DEFAULT_SAMPLE_RATE**: Sample rate for the SDR. Higher = more bandwidth but more CPU usage. Common values:
- 1.024 MHz - Low bandwidth, lowest CPU
- 2.048 MHz - Standard (recommended)
- 2.4 MHz - High bandwidth
- 3.2 MHz - Maximum bandwidth (high CPU)

**DEFAULT_GAIN**: 
- `auto` - Automatic gain control (recommended)
- `0-50` - Manual gain value

**AUDIO_DEMOD_MODE**:
- `wbfm` - Wideband FM (for broadcast FM radio)
- `fm` - Narrowband FM (for 2-way radio)
- `am` - Amplitude modulation (for AM radio, aviation)
- `usb` - Upper sideband (for HF communications)
- `lsb` - Lower sideband (for HF communications)

### Location Settings

```bash
# Your location for AI station finder
DEFAULT_ZIP_CODE=70508
DEFAULT_CITY=Lafayette
DEFAULT_STATE=LA
DEFAULT_COUNTRY=US
```

The AI Station Finder uses this location to recommend local radio stations. Set your ZIP code for best results.

### AI Integration

```bash
# OpenAI API (for enhanced AI features)
OPENAI_API_KEY=

# Anthropic Claude API (alternative to OpenAI)
ANTHROPIC_API_KEY=
```

**Optional**: If you want enhanced AI-powered station finding capabilities, add your API key here. The station finder works without API keys using built-in database, but AI integration provides more comprehensive results.

To get an API key:
- OpenAI: https://platform.openai.com/api-keys
- Anthropic: https://console.anthropic.com/

### Feature Flags

```bash
# Enable/disable features
ENABLE_AI_STATION_FINDER=true
ENABLE_RECORDING=true
ENABLE_STREAMING=true
ENABLE_SCANNER=true
```

Set to `false` to disable any feature you don't need.

## Environment-Specific Configuration

You can create multiple environment files for different scenarios:

- `.env.development` - For development/testing
- `.env.production` - For production deployment
- `.env.local` - For local overrides (gitignored)

Load specific environment:
```bash
# In your shell
export ENV_FILE=.env.production
python3 app.py
```

Or modify `config.py` to load different files.

## Security Best Practices

1. **Never commit `.env` files to git** - They're in `.gitignore` by default
2. **Use strong values** - Don't use defaults in production
3. **Restrict CORS** - Set `CORS_ORIGINS` to specific domains in production
4. **Limit network exposure** - Use `FLASK_HOST=127.0.0.1` if not needed on network
5. **Protect API keys** - Keep your OpenAI/Anthropic keys secret
6. **Use HTTPS in production** - Run behind nginx or Apache with SSL

## Troubleshooting

### Configuration not loading

1. Check `.env` file exists in project root
2. Verify file permissions: `chmod 600 .env`
3. Check for syntax errors (no spaces around `=`)
4. Enable debug: `DEBUG=true` and check logs

### Directories not created

The application auto-creates directories on startup. If this fails:
```bash
sudo mkdir -p /opt/ai-sdr/logs /opt/ai-sdr/recordings
sudo chown -R $USER:$USER /opt/ai-sdr
```

### SDR not connecting

Check RTL-SDR is detected:
```bash
rtl_test
```

If not found, install drivers (see main README).

### Audio streaming not working

1. Verify `STREAM_IP` matches your server's IP
2. Check firewall allows port 8000
3. Verify `rtl_fm` is installed: `which rtl_fm`

### Station finder not working

1. Check your ZIP code is valid US format
2. Verify internet connection (for geocoding API)
3. Check logs for error messages: `tail -f /opt/ai-sdr/logs/app.log`

## Example Configurations

### Local Development
```bash
BASE_DIR=./dev-data
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
DEBUG=true
LOG_LEVEL=DEBUG
DEFAULT_ZIP_CODE=70508
ENABLE_RECORDING=false
```

### Production Server
```bash
BASE_DIR=/opt/ai-sdr
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
STREAM_IP=192.168.1.100
DEBUG=false
LOG_LEVEL=INFO
DEFAULT_ZIP_CODE=70508
OPENAI_API_KEY=sk-...
ENABLE_AI_STATION_FINDER=true
```

### Minimal Setup
```bash
BASE_DIR=/opt/ai-sdr
DEFAULT_ZIP_CODE=70508
```

All other settings will use reasonable defaults.

## Advanced: Configuration Validation

The Config class automatically validates settings on startup. Check logs for validation errors:

```bash
tail -f /opt/ai-sdr/logs/app.log | grep -i config
```

Common validation messages:
- "Configuration loaded successfully" - All OK
- "Using default value for..." - Optional setting not provided
- "Invalid value for..." - Check your .env file
- "Directory created..." - App created required directories

## Support

For configuration issues, check:
1. Application logs: `/opt/ai-sdr/logs/app.log`
2. Example file: `.env.example` for all available options
3. GitHub Issues: https://github.com/GerdsenAI/AD-SDR/issues
