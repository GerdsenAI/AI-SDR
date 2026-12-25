# AI-SDR Build Scripts

This directory contains build scripts and configurations for creating distributable installers for AI-SDR.

## Overview

AI-SDR uses **PyInstaller** to create standalone executables and platform-specific installers:

- **Windows**: `.exe` executable + Inno Setup installer
- **macOS**: `.app` bundle + `.dmg` disk image
- **Linux**: Standalone binary + `.tar.gz` archive

## Quick Start

### Automated Builds (GitHub Actions)

Builds are automatically created when you push a version tag:

```bash
git tag v1.1.0
git push origin v1.1.0
```

This triggers the GitHub Actions workflow which builds for all platforms and creates a release.

### Manual Builds

#### Windows

```batch
cd build_scripts
build_windows.bat
```

**Requirements:**
- Python 3.10+
- PyInstaller: `pip install pyinstaller`
- (Optional) Inno Setup 6: https://jrsoftware.org/isdl.php

**Output:**
- `dist/AI-SDR/AI-SDR.exe` - Standalone executable
- `dist/AI-SDR-1.1.0-Setup.exe` - Installer (if Inno Setup installed)

#### macOS

```bash
cd build_scripts
./build_macos.sh
```

**Requirements:**
- macOS 11+
- Python 3.10+
- PyInstaller: `pip install pyinstaller`
- Xcode Command Line Tools

**Output:**
- `dist/AI-SDR.app` - Application bundle
- `dist/AI-SDR-1.1.0-macOS.dmg` - Disk image installer

#### Linux

```bash
pyinstaller AI-SDR.spec --clean --noconfirm
cd dist
tar -czf AI-SDR-1.1.0-Linux.tar.gz AI-SDR
```

**Requirements:**
- Python 3.10+
- System dependencies (see requirements.txt)
- PyInstaller: `pip install pyinstaller`

**Output:**
- `dist/AI-SDR/` - Standalone directory
- `dist/AI-SDR-1.1.0-Linux.tar.gz` - Archive

## Build Configuration

### PyInstaller Spec File

The main configuration is in `AI-SDR.spec`:

```python
# Key settings:
- console=False          # GUI application (no console window)
- onefile=False          # Directory mode (faster startup)
- icon='assets/icon'     # Application icon
- hiddenimports=[...]    # Additional modules to include
```

### Platform-Specific Notes

#### Windows
- Uses `icon.ico` from `assets/`
- Inno Setup script: `installer.iss`
- Requires Visual C++ Redistributable (included in installer)

#### macOS
- Uses `icon.icns` from `assets/`
- Creates code-signed bundle (if developer certificate available)
- DMG includes Applications symlink for easy installation

#### Linux
- Includes all Qt6 plugins
- May need to install system dependencies on target system
- AppImage support coming soon

## Icons

Place application icons in the `assets/` directory:

- `icon.ico` - Windows icon (256x256)
- `icon.icns` - macOS icon set
- `icon.png` - Linux icon (512x512)

### Creating Icons

From a PNG source image:

```bash
# macOS icns
mkdir icon.iconset
sips -z 16 16     icon.png --out icon.iconset/icon_16x16.png
sips -z 32 32     icon.png --out icon.iconset/icon_16x16@2x.png
# ... (repeat for all sizes)
iconutil -c icns icon.iconset

# Windows ico
convert icon.png -define icon:auto-resize=256,128,64,48,32,16 icon.ico
```

## Signing (Optional)

### macOS Code Signing

```bash
# Sign the app
codesign --deep --force --verify --verbose \
  --sign "Developer ID Application: Your Name" \
  dist/AI-SDR.app

# Verify
codesign --verify --deep --strict --verbose=2 dist/AI-SDR.app
spctl -a -t exec -vv dist/AI-SDR.app
```

### Windows Code Signing

```batch
REM Sign with certificate
signtool sign /f certificate.pfx /p password /t http://timestamp.digicert.com dist\AI-SDR.exe
```

## Testing Builds

### Windows
```batch
cd dist\AI-SDR
AI-SDR.exe
```

### macOS
```bash
open dist/AI-SDR.app
```

### Linux
```bash
cd dist/AI-SDR
./AI-SDR
```

## Troubleshooting

### "Module not found" errors
Add missing modules to `hiddenimports` in `AI-SDR.spec`

### Missing data files
Add to `datas` list in `AI-SDR.spec`

### Large executable size
- Remove unused imports in code
- Exclude large packages in `excludes`
- Use UPX compression (already enabled)

### macOS Gatekeeper issues
- Code sign the application
- Or: Right-click → Open (first launch only)

### Windows antivirus false positives
- Code sign the executable
- Submit to antivirus vendors for whitelisting

## CI/CD Pipeline

The GitHub Actions workflow (`.github/workflows/build-release.yml`) automatically:

1. Builds for Windows, macOS, and Linux
2. Creates installers/packages
3. Uploads artifacts
4. Creates GitHub release (on tag push)
5. Attaches all binaries to release

## Release Process

1. Update version in:
   - `main.py`
   - `AI-SDR.spec`
   - `CHANGELOG.md`

2. Commit changes:
   ```bash
   git commit -am "Release v1.1.0"
   ```

3. Create and push tag:
   ```bash
   git tag v1.1.0
   git push origin v1.1.0
   ```

4. GitHub Actions will build and create release automatically

5. Edit release on GitHub to add release notes

## Size Optimization Tips

- Use `--exclude-module` for unused packages
- Enable UPX compression
- Strip debug symbols on Linux
- Use `--log-level ERROR` during build

## Support

For build issues, check:
- PyInstaller documentation: https://pyinstaller.org
- Inno Setup documentation: https://jrsoftware.org/ishelp/
- GitHub Actions logs: Actions tab

## License

Build scripts are part of the AI-SDR project and are licensed under the
[GNU General Public License v3.0 (GPL-3.0)](../LICENSE).
