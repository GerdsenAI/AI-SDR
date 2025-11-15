#!/usr/bin/env python3
"""
Main Application Window for AI-SDR
Integrates all components: SDR control, spectrum/waterfall, antenna calc, AI chat
"""
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QTabWidget, QLabel, QPushButton, QComboBox,
                             QDoubleSpinBox, QGroupBox, QGridLayout, QTextEdit,
                             QLineEdit, QMessageBox, QStatusBar, QSlider,
                             QCheckBox, QFileDialog, QSpinBox)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt6.QtGui import QAction, QIcon
import numpy as np
import sys
import os
import logging

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.sdr_interface import SDRController
from core.signal_processor import SignalProcessor
from ai.llm_interface import LLMInterface
from utils.config_manager import get_config
from ui.spectrum_widget import CombinedSpectrumWidget
from ui.antenna_widget import AntennaCalculatorWidget


class SDRWorker(QThread):
    """Worker thread for SDR signal processing"""
    new_data = pyqtSignal(np.ndarray, np.ndarray, np.ndarray, float)

    def __init__(self, sdr_controller: SDRController, processor: SignalProcessor):
        super().__init__()
        self.sdr = sdr_controller
        self.processor = processor
        self.running = False

    def run(self):
        """Main processing loop"""
        self.running = True
        while self.running:
            # Get samples from SDR
            samples = self.sdr.get_samples_from_queue(timeout=0.1)

            if samples is not None and len(samples) > 0:
                # Compute FFT
                freqs, power_db = self.processor.compute_fft(samples)

                # Get waterfall data
                waterfall = self.processor.get_waterfall_data()

                # Get center frequency
                if self.sdr.device:
                    center_freq = self.sdr.device.center_freq
                else:
                    center_freq = 100e6

                # Emit signal with data
                self.new_data.emit(freqs, power_db, waterfall, center_freq)

            # Small sleep to avoid CPU hammering
            self.msleep(33)  # ~30 FPS

    def stop(self):
        """Stop the worker"""
        self.running = False


class MainWindow(QMainWindow):
    """Main Application Window"""

    def __init__(self):
        super().__init__()

        # Load configuration
        self.config = get_config()

        # Initialize components
        self.sdr_controller = SDRController()
        self.signal_processor = SignalProcessor()
        self.llm_interface = None

        # Worker thread
        self.worker = None

        # State
        self.is_streaming = False

        self.init_ui()
        self.setup_timers()

        # Try to initialize LLM
        self.init_llm()

    def init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle("AI-SDR - Intelligent Software Defined Radio")
        self.setGeometry(100, 100, 1400, 900)

        # Apply dark theme
        self.apply_dark_theme()

        # Create menu bar
        self.create_menu_bar()

        # Create central widget with tabs
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # Tab widget
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Tab 1: Main SDR Control and Visualization
        self.create_main_tab()

        # Tab 2: Antenna Calculator
        self.create_antenna_tab()

        # Tab 3: AI Assistant
        self.create_ai_tab()

        # Tab 4: Settings
        self.create_settings_tab()

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def create_main_tab(self):
        """Create main SDR control tab"""
        main_tab = QWidget()
        layout = QHBoxLayout()

        # Left panel: Controls
        left_panel = self.create_control_panel()
        layout.addWidget(left_panel, stretch=1)

        # Right panel: Visualization
        self.spectrum_widget = CombinedSpectrumWidget()
        layout.addWidget(self.spectrum_widget, stretch=3)

        main_tab.setLayout(layout)
        self.tab_widget.addTab(main_tab, "SDR Control")

    def create_control_panel(self) -> QWidget:
        """Create SDR control panel"""
        panel = QWidget()
        layout = QVBoxLayout()

        # Device control
        device_group = QGroupBox("Device Control")
        device_layout = QGridLayout()

        self.connect_button = QPushButton("Connect SDR")
        self.connect_button.clicked.connect(self.toggle_sdr_connection)
        device_layout.addWidget(self.connect_button, 0, 0, 1, 2)

        self.device_info_label = QLabel("No device connected")
        self.device_info_label.setWordWrap(True)
        device_layout.addWidget(self.device_info_label, 1, 0, 1, 2)

        device_group.setLayout(device_layout)
        layout.addWidget(device_group)

        # Frequency control
        freq_group = QGroupBox("Frequency")
        freq_layout = QGridLayout()

        freq_layout.addWidget(QLabel("Center (MHz):"), 0, 0)
        self.freq_spinbox = QDoubleSpinBox()
        self.freq_spinbox.setRange(0.1, 6000)
        self.freq_spinbox.setValue(100.0)
        self.freq_spinbox.setDecimals(3)
        self.freq_spinbox.setSingleStep(0.1)
        self.freq_spinbox.valueChanged.connect(self.set_frequency)
        freq_layout.addWidget(self.freq_spinbox, 0, 1)

        freq_layout.addWidget(QLabel("Sample Rate:"), 1, 0)
        self.samplerate_combo = QComboBox()
        self.samplerate_combo.addItems([
            "250 kHz", "1.024 MHz", "1.536 MHz",
            "1.92 MHz", "2.048 MHz", "2.4 MHz", "2.56 MHz"
        ])
        self.samplerate_combo.setCurrentText("2.048 MHz")
        self.samplerate_combo.currentTextChanged.connect(self.set_sample_rate)
        freq_layout.addWidget(self.samplerate_combo, 1, 1)

        freq_group.setLayout(freq_layout)
        layout.addWidget(freq_group)

        # Gain control
        gain_group = QGroupBox("Gain")
        gain_layout = QVBoxLayout()

        self.gain_auto_cb = QCheckBox("Auto Gain")
        self.gain_auto_cb.setChecked(True)
        self.gain_auto_cb.stateChanged.connect(self.toggle_auto_gain)
        gain_layout.addWidget(self.gain_auto_cb)

        self.gain_slider = QSlider(Qt.Orientation.Horizontal)
        self.gain_slider.setRange(0, 496)
        self.gain_slider.setValue(300)
        self.gain_slider.setEnabled(False)
        self.gain_slider.valueChanged.connect(self.set_gain)
        gain_layout.addWidget(self.gain_slider)

        self.gain_label = QLabel("Gain: Auto")
        gain_layout.addWidget(self.gain_label)

        gain_group.setLayout(gain_layout)
        layout.addWidget(gain_group)

        # Demodulation
        demod_group = QGroupBox("Demodulation")
        demod_layout = QGridLayout()

        demod_layout.addWidget(QLabel("Mode:"), 0, 0)
        self.demod_combo = QComboBox()
        self.demod_combo.addItems(["None", "AM", "FM", "NFM", "USB", "LSB", "CW"])
        demod_layout.addWidget(self.demod_combo, 0, 1)

        self.audio_button = QPushButton("Start Audio")
        self.audio_button.setEnabled(False)
        demod_layout.addWidget(self.audio_button, 1, 0, 1, 2)

        demod_group.setLayout(demod_layout)
        layout.addWidget(demod_group)

        # Quick presets
        presets_group = QGroupBox("Quick Presets")
        presets_layout = QVBoxLayout()

        presets = [
            ("FM Radio", 100.0),
            ("Aircraft", 125.0),
            ("Weather", 162.5),
            ("2m Ham", 146.0),
            ("70cm Ham", 440.0),
            ("ADS-B", 1090.0)
        ]

        for name, freq in presets:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, f=freq: self.set_frequency_value(f))
            presets_layout.addWidget(btn)

        presets_group.setLayout(presets_layout)
        layout.addWidget(presets_group)

        # Signal info
        signal_group = QGroupBox("Signal Info")
        signal_layout = QVBoxLayout()

        self.signal_info_label = QLabel("RSSI: -- dBm\nSNR: -- dB")
        signal_layout.addWidget(self.signal_info_label)

        signal_group.setLayout(signal_layout)
        layout.addWidget(signal_group)

        layout.addStretch()

        panel.setLayout(layout)
        return panel

    def create_antenna_tab(self):
        """Create antenna calculator tab"""
        self.antenna_widget = AntennaCalculatorWidget()
        self.tab_widget.addTab(self.antenna_widget, "Antenna Calculator")

    def create_ai_tab(self):
        """Create AI assistant tab"""
        ai_tab = QWidget()
        layout = QVBoxLayout()

        # LLM Connection
        conn_group = QGroupBox("LLM Connection")
        conn_layout = QGridLayout()

        conn_layout.addWidget(QLabel("Provider:"), 0, 0)
        self.llm_provider_combo = QComboBox()
        self.llm_provider_combo.addItems(["Ollama", "vLLM/LM Studio", "OpenAI-Compatible"])
        conn_layout.addWidget(self.llm_provider_combo, 0, 1)

        conn_layout.addWidget(QLabel("API Base:"), 1, 0)
        self.llm_api_base = QLineEdit()
        self.llm_api_base.setText(self.config.get('ai.llm.api_base', 'http://localhost:11434'))
        conn_layout.addWidget(self.llm_api_base, 1, 1)

        conn_layout.addWidget(QLabel("Model:"), 2, 0)
        self.llm_model_combo = QComboBox()
        conn_layout.addWidget(self.llm_model_combo, 2, 1)

        self.llm_connect_button = QPushButton("Connect & List Models")
        self.llm_connect_button.clicked.connect(self.connect_llm)
        conn_layout.addWidget(self.llm_connect_button, 3, 0, 1, 2)

        self.llm_status_label = QLabel("Not connected")
        conn_layout.addWidget(self.llm_status_label, 4, 0, 1, 2)

        conn_group.setLayout(conn_layout)
        layout.addWidget(conn_group)

        # Chat interface
        chat_group = QGroupBox("AI Assistant Chat")
        chat_layout = QVBoxLayout()

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setPlaceholderText("AI responses will appear here...")
        chat_layout.addWidget(self.chat_display)

        # Input
        input_layout = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Ask about signals, frequencies, antennas, or radio concepts...")
        self.chat_input.returnPressed.connect(self.send_chat_message)
        input_layout.addWidget(self.chat_input)

        self.chat_send_button = QPushButton("Send")
        self.chat_send_button.clicked.connect(self.send_chat_message)
        input_layout.addWidget(self.chat_send_button)

        chat_layout.addLayout(input_layout)

        # Quick prompts
        quick_layout = QHBoxLayout()
        quick_prompts = [
            ("Explain Current Frequency", self.explain_current_frequency),
            ("Suggest Antenna", self.suggest_antenna_ai),
            ("Clear Chat", self.clear_chat)
        ]

        for text, handler in quick_prompts:
            btn = QPushButton(text)
            btn.clicked.connect(handler)
            quick_layout.addWidget(btn)

        chat_layout.addLayout(quick_layout)

        chat_group.setLayout(chat_layout)
        layout.addWidget(chat_group, stretch=1)

        ai_tab.setLayout(layout)
        self.tab_widget.addTab(ai_tab, "AI Assistant")

    def create_settings_tab(self):
        """Create settings tab"""
        settings_tab = QWidget()
        layout = QVBoxLayout()

        # FFT Settings
        fft_group = QGroupBox("FFT Settings")
        fft_layout = QGridLayout()

        fft_layout.addWidget(QLabel("FFT Size:"), 0, 0)
        self.fft_size_combo = QComboBox()
        self.fft_size_combo.addItems(["256", "512", "1024", "2048", "4096", "8192"])
        self.fft_size_combo.setCurrentText("2048")
        fft_layout.addWidget(self.fft_size_combo, 0, 1)

        fft_layout.addWidget(QLabel("Window:"), 1, 0)
        self.window_combo = QComboBox()
        self.window_combo.addItems(["Hann", "Hamming", "Blackman", "Bartlett"])
        fft_layout.addWidget(self.window_combo, 1, 1)

        fft_layout.addWidget(QLabel("Averaging:"), 2, 0)
        self.avg_spinbox = QSpinBox()
        self.avg_spinbox.setRange(1, 20)
        self.avg_spinbox.setValue(3)
        fft_layout.addWidget(self.avg_spinbox, 2, 1)

        fft_group.setLayout(fft_layout)
        layout.addWidget(fft_group)

        # Waterfall settings
        waterfall_group = QGroupBox("Waterfall Settings")
        waterfall_layout = QGridLayout()

        waterfall_layout.addWidget(QLabel("Color Map:"), 0, 0)
        self.colormap_combo = QComboBox()
        self.colormap_combo.addItems(["viridis", "plasma", "inferno", "magma", "turbo", "jet"])
        self.colormap_combo.currentTextChanged.connect(
            lambda name: self.spectrum_widget.set_colormap(name)
        )
        waterfall_layout.addWidget(self.colormap_combo, 0, 1)

        waterfall_group.setLayout(waterfall_layout)
        layout.addWidget(waterfall_group)

        # Theme
        theme_group = QGroupBox("Appearance")
        theme_layout = QVBoxLayout()

        self.dark_theme_cb = QCheckBox("Dark Theme")
        self.dark_theme_cb.setChecked(True)
        theme_layout.addWidget(self.dark_theme_cb)

        theme_group.setLayout(theme_layout)
        layout.addWidget(theme_group)

        layout.addStretch()
        settings_tab.setLayout(layout)
        self.tab_widget.addTab(settings_tab, "Settings")

    def create_menu_bar(self):
        """Create menu bar"""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        save_action = QAction("&Save Configuration", self)
        save_action.triggered.connect(self.save_config)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def apply_dark_theme(self):
        """Apply dark theme stylesheet"""
        dark_style = """
        QMainWindow, QWidget {
            background-color: #2b2b2b;
            color: #ffffff;
        }
        QGroupBox {
            border: 1px solid #555555;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
            font-weight: bold;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }
        QPushButton {
            background-color: #3d7dd8;
            border: none;
            border-radius: 4px;
            padding: 8px;
            color: white;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #4a8de8;
        }
        QPushButton:pressed {
            background-color: #2d6dc8;
        }
        QPushButton:disabled {
            background-color: #555555;
            color: #888888;
        }
        QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
            background-color: #3b3b3b;
            border: 1px solid #555555;
            border-radius: 3px;
            padding: 5px;
            color: #ffffff;
        }
        QLabel {
            color: #dddddd;
        }
        QTabWidget::pane {
            border: 1px solid #555555;
        }
        QTabBar::tab {
            background-color: #3b3b3b;
            color: #ffffff;
            padding: 8px 20px;
            border: 1px solid #555555;
        }
        QTabBar::tab:selected {
            background-color: #4a8de8;
        }
        QStatusBar {
            background-color: #1b1b1b;
            color: #aaaaaa;
        }
        """
        self.setStyleSheet(dark_style)

    def setup_timers(self):
        """Setup update timers"""
        # Status update timer
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(1000)  # Update every second

    def init_llm(self):
        """Initialize LLM connection from config"""
        try:
            api_base = self.config.get('ai.llm.api_base', 'http://localhost:11434')
            provider = self.config.get('ai.llm.provider', 'ollama')

            self.llm_interface = LLMInterface(provider, api_base)
            success, message = self.llm_interface.connect()

            if success:
                # List models
                models = self.llm_interface.list_models()
                for model in models:
                    self.llm_model_combo.addItem(model.name)

                # Set default model
                if len(models) > 0:
                    self.llm_interface.set_model(models[0].name)
                    self.llm_status_label.setText(f"✓ Connected: {message}")
                    self.llm_status_label.setStyleSheet("color: #4CAF50")
            else:
                self.llm_status_label.setText(f"✗ {message}")
                self.llm_status_label.setStyleSheet("color: #FF5555")

        except Exception as e:
            logging.error(f"Failed to initialize LLM: {e}")

    def connect_llm(self):
        """Connect to LLM provider"""
        api_base = self.llm_api_base.text()
        provider_map = {
            "Ollama": "ollama",
            "vLLM/LM Studio": "vllm",
            "OpenAI-Compatible": "openai-compatible"
        }
        provider = provider_map.get(self.llm_provider_combo.currentText(), "ollama")

        self.llm_interface = LLMInterface(provider, api_base)
        success, message = self.llm_interface.connect()

        if success:
            # Clear and repopulate models
            self.llm_model_combo.clear()
            models = self.llm_interface.list_models()

            for model in models:
                self.llm_model_combo.addItem(model.name)

            if len(models) > 0:
                self.llm_interface.set_model(models[0].name)

            self.llm_status_label.setText(f"✓ Connected: {message}")
            self.llm_status_label.setStyleSheet("color: #4CAF50")

            # Save to config
            self.config.set('ai.llm.api_base', api_base)
            self.config.set('ai.llm.provider', provider)
            self.config.save_config()

            QMessageBox.information(self, "Success", f"Connected to LLM!\n{message}")
        else:
            self.llm_status_label.setText(f"✗ {message}")
            self.llm_status_label.setStyleSheet("color: #FF5555")
            QMessageBox.warning(self, "Connection Failed", message)

    def toggle_sdr_connection(self):
        """Connect/disconnect SDR"""
        if not self.sdr_controller.is_open():
            # Detect and connect
            devices = self.sdr_controller.detect_devices()

            if len(devices) == 0:
                QMessageBox.warning(self, "No Device", "No SDR devices detected!")
                return

            # Open first device
            success = self.sdr_controller.open_device('auto', 0)

            if success:
                self.connect_button.setText("Disconnect SDR")
                info = self.sdr_controller.get_device_info()
                self.device_info_label.setText(f"✓ {info.get('type', 'Unknown')} connected")

                # Start streaming
                self.sdr_controller.start_stream()

                # Start worker thread
                self.worker = SDRWorker(self.sdr_controller, self.signal_processor)
                self.worker.new_data.connect(self.update_spectrum_display)
                self.worker.start()

                self.is_streaming = True
                self.status_bar.showMessage("SDR connected and streaming")

                # Enable audio
                self.audio_button.setEnabled(True)
            else:
                QMessageBox.warning(self, "Error", "Failed to open SDR device")
        else:
            # Disconnect
            if self.worker:
                self.worker.stop()
                self.worker.wait()
                self.worker = None

            self.sdr_controller.stop_stream()
            self.sdr_controller.close_device()

            self.connect_button.setText("Connect SDR")
            self.device_info_label.setText("No device connected")
            self.is_streaming = False
            self.audio_button.setEnabled(False)
            self.status_bar.showMessage("SDR disconnected")

    def set_frequency(self):
        """Set SDR frequency with error handling"""
        try:
            freq_mhz = self.freq_spinbox.value()
            if self.sdr_controller.is_open():
                success, message = self.sdr_controller.set_center_frequency(freq_mhz * 1e6)
                if success:
                    self.status_bar.showMessage(message, 3000)
                else:
                    self.status_bar.showMessage(f"Error: {message}", 5000)
                    QMessageBox.warning(self, "Frequency Error", message)
            else:
                self.status_bar.showMessage("No SDR connected", 3000)
        except Exception as e:
            error_msg = f"Failed to set frequency: {str(e)}"
            logging.error(error_msg)
            QMessageBox.critical(self, "Error", error_msg)

    def set_frequency_value(self, freq_mhz: float):
        """Set frequency value directly"""
        try:
            self.freq_spinbox.setValue(freq_mhz)
        except Exception as e:
            logging.error(f"Failed to set frequency value: {e}")

    def set_sample_rate(self):
        """Set sample rate with error handling"""
        try:
            text = self.samplerate_combo.currentText()
            rate_map = {
                "250 kHz": 0.25e6,
                "1.024 MHz": 1.024e6,
                "1.536 MHz": 1.536e6,
                "1.92 MHz": 1.92e6,
                "2.048 MHz": 2.048e6,
                "2.4 MHz": 2.4e6,
                "2.56 MHz": 2.56e6
            }
            rate = rate_map.get(text, 2.048e6)

            if self.sdr_controller.is_open():
                success, message = self.sdr_controller.set_sample_rate(rate)
                if success:
                    self.signal_processor.sample_rate = rate
                    self.status_bar.showMessage(message, 3000)
                else:
                    self.status_bar.showMessage(f"Error: {message}", 5000)
                    QMessageBox.warning(self, "Sample Rate Error", message)
            else:
                self.status_bar.showMessage("No SDR connected", 3000)
        except Exception as e:
            error_msg = f"Failed to set sample rate: {str(e)}"
            logging.error(error_msg)
            QMessageBox.critical(self, "Error", error_msg)

    def toggle_auto_gain(self):
        """Toggle auto gain with error handling"""
        try:
            auto = self.gain_auto_cb.isChecked()
            self.gain_slider.setEnabled(not auto)

            if auto:
                if self.sdr_controller.is_open():
                    success, message = self.sdr_controller.set_gain('auto')
                    if not success:
                        self.status_bar.showMessage(f"Warning: {message}", 5000)
                self.gain_label.setText("Gain: Auto")
            else:
                self.set_gain()
        except Exception as e:
            logging.error(f"Failed to toggle auto gain: {e}")

    def set_gain(self):
        """Set gain value with error handling"""
        try:
            gain_val = self.gain_slider.value() / 10.0  # Convert to dB
            if self.sdr_controller.is_open() and not self.gain_auto_cb.isChecked():
                success, message = self.sdr_controller.set_gain(gain_val)
                if success:
                    self.status_bar.showMessage(message, 3000)
                else:
                    self.status_bar.showMessage(f"Warning: {message}", 5000)
            self.gain_label.setText(f"Gain: {gain_val:.1f} dB")
        except Exception as e:
            logging.error(f"Failed to set gain: {e}")

    def update_spectrum_display(self, freqs, power_db, waterfall, center_freq):
        """Update spectrum and waterfall displays"""
        self.spectrum_widget.update_data(freqs, power_db, waterfall, center_freq)

    def update_status(self):
        """Update status information"""
        if self.is_streaming and self.sdr_controller.is_open():
            # Get current samples for signal info
            samples = self.sdr_controller.get_samples_from_queue(timeout=0.01)
            if samples is not None and len(samples) > 0:
                rssi = self.signal_processor.measure_signal_strength(samples)
                snr = self.signal_processor.estimate_snr(samples)
                self.signal_info_label.setText(f"RSSI: {rssi:.1f} dBm\nSNR: {snr:.1f} dB")

    def send_chat_message(self):
        """Send message to AI with enhanced error handling"""
        try:
            # Validate LLM connection
            if not self.llm_interface:
                QMessageBox.warning(self, "LLM Not Connected",
                                  "Please connect to an LLM provider first!\n\n"
                                  "Go to the AI Assistant tab and click 'Connect & List Models'.")
                return

            if not self.llm_interface.is_connected:
                QMessageBox.warning(self, "LLM Not Connected",
                                  "LLM connection lost. Please reconnect.\n\n"
                                  "Check your LLM provider settings and try connecting again.")
                return

            if not self.llm_interface.current_model:
                QMessageBox.warning(self, "No Model Selected",
                                  "Please select a model from the dropdown first!")
                return

            message = self.chat_input.text().strip()
            if not message:
                return

            # Display user message
            self.chat_display.append(f"<b>You:</b> {message}")
            self.chat_display.append("")  # Add spacing

            # Disable input while processing
            self.chat_input.setEnabled(False)
            self.chat_send_button.setEnabled(False)
            self.status_bar.showMessage("Processing with AI...", 0)

            # Get model
            model = self.llm_model_combo.currentText()
            if model:
                self.llm_interface.set_model(model)

            # Get response
            response = self.llm_interface.chat(
                message,
                system_prompt=self.llm_interface.get_sdr_system_prompt()
            )

            # Check if response is an error
            if response.startswith("Error:"):
                self.chat_display.append(f"<b style='color:#FF5555'>AI Error:</b> {response}")
                QMessageBox.warning(self, "AI Error", response)
            else:
                # Display response
                self.chat_display.append(f"<b>AI:</b> {response}")

            self.chat_display.append("<hr>")

            # Clear input
            self.chat_input.clear()

            # Re-enable input
            self.chat_input.setEnabled(True)
            self.chat_send_button.setEnabled(True)
            self.status_bar.showMessage("Ready", 3000)

            # Scroll to bottom
            self.chat_display.verticalScrollBar().setValue(
                self.chat_display.verticalScrollBar().maximum()
            )

        except Exception as e:
            error_msg = f"Error communicating with AI: {str(e)}"
            logging.error(error_msg)
            self.chat_display.append(f"<b style='color:#FF5555'>Error:</b> {error_msg}")
            QMessageBox.critical(self, "AI Error", error_msg)

            # Re-enable input
            self.chat_input.setEnabled(True)
            self.chat_send_button.setEnabled(True)
            self.status_bar.showMessage("Error occurred", 5000)

    def explain_current_frequency(self):
        """Ask AI to explain current frequency"""
        freq_mhz = self.freq_spinbox.value()
        self.chat_input.setText(f"Explain what {freq_mhz:.1f} MHz is used for")
        self.send_chat_message()

    def suggest_antenna_ai(self):
        """Ask AI for antenna suggestion"""
        freq_mhz = self.freq_spinbox.value()
        self.chat_input.setText(f"Suggest the best antenna for {freq_mhz:.1f} MHz")
        self.send_chat_message()

    def clear_chat(self):
        """Clear chat history"""
        self.chat_display.clear()
        if self.llm_interface:
            self.llm_interface.clear_history()

    def save_config(self):
        """Save configuration"""
        self.config.save_config()
        QMessageBox.information(self, "Saved", "Configuration saved successfully!")

    def show_about(self):
        """Show about dialog"""
        about_text = """
        <h2>AI-SDR</h2>
        <p><b>Intelligent Software Defined Radio</b></p>
        <p>Version 1.0.0</p>
        <hr>
        <p>A comprehensive, AI-enhanced SDR application that runs entirely locally.</p>
        <p><b>Features:</b></p>
        <ul>
        <li>Real-time spectrum analyzer and waterfall display</li>
        <li>Antenna calculator with visual diagrams</li>
        <li>Local AI integration (Ollama, vLLM, LM Studio)</li>
        <li>Multiple demodulation modes</li>
        <li>Cross-platform support</li>
        </ul>
        <p><b>Hardware Support:</b> RTL-SDR, HackRF, LimeSDR, and more via SoapySDR</p>
        <p>Licensed under GPL-3.0</p>
        """
        QMessageBox.about(self, "About AI-SDR", about_text)

    def closeEvent(self, event):
        """Handle window close"""
        # Stop worker
        if self.worker:
            self.worker.stop()
            self.worker.wait()

        # Close SDR
        if self.sdr_controller.is_open():
            self.sdr_controller.stop_stream()
            self.sdr_controller.close_device()

        # Save config
        self.config.save_config()

        event.accept()
