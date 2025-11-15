# AI-SDR Assets

This directory contains application assets used during the build process.

## Icons

Application icons should be placed here in the following formats:

- `icon.ico` - Windows icon (256x256 or multi-resolution)
- `icon.icns` - macOS icon set (contains multiple resolutions)
- `icon.png` - Source icon image (512x512 recommended)

### Creating Icons

If you have a source PNG image (`icon.png`), you can create platform-specific icons:

#### macOS (.icns)

```bash
# Create iconset directory
mkdir icon.iconset

# Generate all required sizes
sips -z 16 16     icon.png --out icon.iconset/icon_16x16.png
sips -z 32 32     icon.png --out icon.iconset/icon_16x16@2x.png
sips -z 32 32     icon.png --out icon.iconset/icon_32x32.png
sips -z 64 64     icon.png --out icon.iconset/icon_32x32@2x.png
sips -z 128 128   icon.png --out icon.iconset/icon_128x128.png
sips -z 256 256   icon.png --out icon.iconset/icon_128x128@2x.png
sips -z 256 256   icon.png --out icon.iconset/icon_256x256.png
sips -z 512 512   icon.png --out icon.iconset/icon_256x256@2x.png
sips -z 512 512   icon.png --out icon.iconset/icon_512x512.png
sips -z 1024 1024 icon.png --out icon.iconset/icon_512x512@2x.png

# Convert to icns
iconutil -c icns icon.iconset
rm -rf icon.iconset
```

#### Windows (.ico)

Using ImageMagick:
```bash
convert icon.png -define icon:auto-resize=256,128,64,48,32,16 icon.ico
```

Or use an online converter: https://convertio.co/png-ico/

### Placeholder Icons

Until custom icons are created, the build process will use default system icons.

To add custom branding:
1. Create `icon.png` (512x512, transparent background recommended)
2. Generate platform-specific formats using commands above
3. Rebuild application

### Icon Design Guidelines

- Use simple, recognizable design
- Include radio/SDR themes (antenna, waveform, spectrum)
- Ensure visibility at small sizes (16x16)
- Use transparent background
- High contrast colors
- Avoid fine details that won't scale well

### Suggested Icon Themes

- Radio antenna symbol
- Spectrum analyzer waveform
- Radio waves
- SDR dongle silhouette
- Combination of antenna + AI element

## Other Assets

- Splash screens
- Background images
- Help documentation images
- Tutorial screenshots

Can be added here as needed.
