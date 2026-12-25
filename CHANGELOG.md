# Changelog

All notable changes to AI-SDR will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Security
- Removed hardcoded private LAN IP (`10.69.7.100`) from printed stream URLs in `stream_server.py` and `network_audio.sh`. Displayed URLs now use `STREAM_HOST` (or `--advertise-host` on the Python server) when set, otherwise a detected host address, falling back to `127.0.0.1`. IPv6 literals are bracketed in printed URLs. Bind address (`STREAM_BIND_HOST`) and port (`STREAM_PORT`) apply to both launchers; `stream_server.py` also accepts `--host`/`--port`.

### Added
- GNU General Public License v3.0 text at repository root (`LICENSE`), matching the project's declared GPL-3.0 license and the Windows installer `LicenseFile` reference.

## [1.2.0] - 2025-11-15

### Added
- **Build Pipeline and Installers**:
  - PyInstaller spec file for cross-platform builds
  - GitHub Actions workflow for automated builds on tag push
  - Windows installer with Inno Setup
  - macOS app bundle and DMG installer
  - Linux portable archive
  - Automated release creation with binaries
  - Build scripts for local development
  - Release creation script with version management

- **Build Documentation**:
  - Comprehensive build instructions in `build_scripts/README.md`
  - Icon asset guidelines
  - Code signing instructions
  - CI/CD pipeline documentation

### Changed
- Updated README with installation instructions for pre-built binaries
- Added development section with build instructions

## [1.1.0] - 2025-01-15

### Added
- **Enhanced Error Handling**: Comprehensive error handling throughout the application
  - All SDR operations now return `(success, message)` tuples
  - User-friendly error messages in message boxes and status bar
  - Automatic retry logic for LLM connections (up to 3 retries with exponential backoff)
  - Graceful degradation when connections fail

- **Improved AI Integration**:
  - Universal model compatibility - works with ANY LLM provider
  - Automatic provider type detection
  - Retry logic for network requests with exponential backoff
  - Better error messages for connection failures
  - Model validation and selection improvements
  - Connection status tracking (`is_connected` flag)
  - Comprehensive status reporting via `get_status()` method

- **Enhanced User Feedback**:
  - Progress indicators during AI processing
  - Status bar messages for all operations (3-5 second display)
  - Input validation with helpful error messages
  - Disabled UI elements during processing to prevent double-clicks
  - Real-time connection status updates

- **Better Parameter Validation**:
  - Frequency validation (positive values, range clamping)
  - Sample rate validation (warns if too high)
  - Gain validation (checks valid range, type validation)
  - LLM parameter validation (temperature, max_tokens clamping)

### Changed
- **LLM Interface Refactored**: Complete rewrite for robustness
  - `ProviderType` enum for type safety
  - Separate error classes (`ConnectionError`, `ModelNotFoundError`)
  - `_request_with_retry()` method for all HTTP requests
  - Better timeout handling (30s for metadata, 120s for generation)
  - Improved response parsing with fallbacks for different API versions

- **SDR Interface Enhanced**:
  - All setter methods now return `(bool, str)` tuples
  - Better logging for all operations
  - Frequency range validation specific to RTL-SDR
  - Sample rate warnings for out-of-range values

- **UI Improvements**:
  - Better chat interface with error highlighting
  - Status messages show for appropriate durations
  - Model selection validates before sending messages
  - Connection state checked before AI operations
  - Auto-scrolling in chat display

### Fixed
- Model loading failures no longer crash the application
- Connection timeouts handled gracefully
- Invalid frequency/gain values rejected with helpful messages
- Chat input re-enabled even if AI request fails
- Status bar cleared properly after operations
- LLM connection state tracked correctly

### Technical
- Added type hints for better code clarity
- Improved exception handling hierarchy
- Better separation of concerns in error handling
- Logging improvements for debugging
- Code documentation enhanced

## [1.0.0] - 2025-01-15

### Added
- Initial release of AI-SDR
- Cross-platform PyQt6 desktop application
- RTL-SDR, HackRF, LimeSDR support via SoapySDR
- Real-time spectrum analyzer and waterfall display
- Antenna calculator with visual diagrams
- Local LLM integration (Ollama, vLLM, LM Studio)
- Multiple demodulation modes (AM, FM, SSB, CW)
- Signal processing with FFT and filters
- Configuration management system
- Database for signal logging
- Comprehensive documentation (README, QUICKSTART)
