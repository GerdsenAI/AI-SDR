#!/bin/bash
# Build script for macOS
# Creates .app bundle and .dmg installer

set -e

echo "=================================="
echo "AI-SDR macOS Build Script"
echo "=================================="
echo ""

# Check if running on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo "Error: This script must be run on macOS"
    exit 1
fi

# Version
VERSION="1.1.0"

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf build dist
mkdir -p dist

# Activate virtual environment if exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Install PyInstaller if not present
pip install pyinstaller pillow

# Build with PyInstaller
echo ""
echo "Building with PyInstaller..."
pyinstaller AI-SDR.spec --clean --noconfirm

# Check if app bundle was created
if [ ! -d "dist/AI-SDR.app" ]; then
    echo "Error: App bundle not created"
    exit 1
fi

echo ""
echo "App bundle created: dist/AI-SDR.app"

# Create DMG installer
echo ""
echo "Creating DMG installer..."

DMG_NAME="AI-SDR-${VERSION}-macOS.dmg"
TMP_DMG="tmp.dmg"

# Create temporary DMG
hdiutil create -srcfolder dist/AI-SDR.app -volname "AI-SDR" -fs HFS+ \
    -fsargs "-c c=64,a=16,e=16" -format UDRW -size 500m "${TMP_DMG}"

# Mount it
device=$(hdiutil attach -readwrite -noverify -noautoopen "${TMP_DMG}" | \
    egrep '^/dev/' | sed 1q | awk '{print $1}')

# Create Applications symlink
ln -s /Applications "/Volumes/AI-SDR/Applications"

# Set background and icon positions
echo '
   tell application "Finder"
     tell disk "AI-SDR"
           open
           set current view of container window to icon view
           set toolbar visible of container window to false
           set statusbar visible of container window to false
           set the bounds of container window to {400, 100, 900, 450}
           set theViewOptions to the icon view options of container window
           set arrangement of theViewOptions to not arranged
           set icon size of theViewOptions to 128
           set position of item "AI-SDR.app" of container window to {100, 100}
           set position of item "Applications" of container window to {400, 100}
           update without registering applications
           delay 5
           close
     end tell
   end tell
' | osascript || true

# Wait a bit
sync
sleep 2

# Unmount
hdiutil detach "${device}" || true

# Compress and finalize
hdiutil convert "${TMP_DMG}" -format UDZO -imagekey zlib-level=9 -o "dist/${DMG_NAME}"
rm -f "${TMP_DMG}"

echo ""
echo "=================================="
echo "Build Complete!"
echo "=================================="
echo ""
echo "App Bundle: dist/AI-SDR.app"
echo "DMG Installer: dist/${DMG_NAME}"
echo ""
echo "To test the app:"
echo "  open dist/AI-SDR.app"
echo ""
echo "To install from DMG:"
echo "  open dist/${DMG_NAME}"
echo ""
