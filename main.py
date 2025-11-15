#!/usr/bin/env python3
"""
AI-SDR - Intelligent Software Defined Radio
Main application entry point

A comprehensive, locally-run AI-enhanced SDR application with:
- Real-time spectrum analyzer and waterfall display
- Antenna calculator with visual diagrams
- Local AI assistant (Ollama, vLLM, LM Studio)
- Multiple demodulation modes (AM, FM, SSB, CW)
- Cross-platform desktop application (PyQt6)

Hardware Support: RTL-SDR, HackRF, LimeSDR via SoapySDR
"""
import sys
import os
import logging
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow
from utils.config_manager import get_config


def setup_logging():
    """Setup logging configuration"""
    log_level = logging.INFO

    # Create logs directory
    os.makedirs('logs', exist_ok=True)

    # Configure logging
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/ai-sdr.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """Main application entry point"""
    # Setup logging
    setup_logging()
    logging.info("Starting AI-SDR application...")

    # Create directories
    os.makedirs('config', exist_ok=True)
    os.makedirs('models', exist_ok=True)
    os.makedirs('database', exist_ok=True)
    os.makedirs('recordings', exist_ok=True)

    # Load configuration
    config = get_config()
    logging.info(f"Configuration loaded from: {config.config_dir}")

    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("AI-SDR")
    app.setOrganizationName("AI-SDR Project")

    # Enable high DPI scaling
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        app.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    # Create and show main window
    window = MainWindow()
    window.show()

    logging.info("Application window displayed")

    # Run application
    exit_code = app.exec()

    logging.info(f"Application exited with code: {exit_code}")
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
