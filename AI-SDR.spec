# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller specification file for AI-SDR
Builds standalone executable for Windows, macOS, and Linux
"""

block_cipher = None

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Collect all data files
datas = []
datas += collect_data_files('PyQt6')
datas += [('config/default_config.yaml', 'config')]
datas += [('ui', 'ui')]

# Collect hidden imports
hiddenimports = []
hiddenimports += collect_submodules('PyQt6')
hiddenimports += collect_submodules('pyqtgraph')
hiddenimports += ['scipy.special._ufuncs_cxx']
hiddenimports += ['rtlsdr', 'SoapySDR']

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'IPython', 'jupyter'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AI-SDR',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # GUI application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.icns' if sys.platform == 'darwin' else 'assets/icon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AI-SDR',
)

# macOS app bundle
if sys.platform == 'darwin':
    app = BUNDLE(
        coll,
        name='AI-SDR.app',
        icon='assets/icon.icns',
        bundle_identifier='com.aisdr.app',
        version='1.2.0',
        info_plist={
            'NSPrincipalClass': 'NSApplication',
            'NSHighResolutionCapable': 'True',
            'CFBundleShortVersionString': '1.2.0',
            'CFBundleVersion': '1.2.0',
            'NSHumanReadableCopyright': 'Copyright © 2025 AI-SDR Project',
        },
    )
