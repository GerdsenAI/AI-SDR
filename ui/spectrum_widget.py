#!/usr/bin/env python3
"""
Spectrum and Waterfall Visualization Widgets
Real-time FFT spectrum analyzer and waterfall display
"""
import numpy as np
import pyqtgraph as pg
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor
import logging


class SpectrumWidget(QWidget):
    """FFT Spectrum Analyzer Widget"""

    def __init__(self):
        super().__init__()
        self.init_ui()

        # Data
        self.freqs = np.array([])
        self.power = np.array([])

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()

        # Create plot widget
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground((30, 30, 40))
        self.plot_widget.setLabel('left', 'Power', units='dBFS')
        self.plot_widget.setLabel('bottom', 'Frequency', units='Hz')
        self.plot_widget.setTitle('Spectrum Analyzer', color='#FFFFFF', size='14pt')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)

        # Create plot line
        self.curve = self.plot_widget.plot(
            pen=pg.mkPen(color=(100, 200, 255), width=2)
        )

        # Add peak marker
        self.peak_marker = pg.ScatterPlotItem(
            size=10,
            pen=pg.mkPen(None),
            brush=pg.mkBrush(255, 100, 100, 200)
        )
        self.plot_widget.addItem(self.peak_marker)

        layout.addWidget(self.plot_widget)

        # Info label
        self.info_label = QLabel("No signal data")
        self.info_label.setStyleSheet("color: #AAAAAA; font-size: 10pt;")
        layout.addWidget(self.info_label)

        self.setLayout(layout)

    def update_spectrum(self, freqs: np.ndarray, power_db: np.ndarray,
                       center_freq: float = 0):
        """
        Update spectrum display

        Args:
            freqs: Frequency array (Hz, relative to center)
            power_db: Power in dB
            center_freq: Center frequency in Hz
        """
        if len(freqs) == 0 or len(power_db) == 0:
            return

        self.freqs = freqs + center_freq
        self.power = power_db

        # Update plot
        self.curve.setData(self.freqs, self.power)

        # Find and mark peak
        if len(self.power) > 0:
            peak_idx = np.argmax(self.power)
            peak_freq = self.freqs[peak_idx]
            peak_power = self.power[peak_idx]

            # Update peak marker
            self.peak_marker.setData([peak_freq], [peak_power])

            # Update info label
            info = f"Peak: {peak_freq/1e6:.3f} MHz @ {peak_power:.1f} dBFS"
            self.info_label.setText(info)

    def set_frequency_range(self, center_freq: float, span: float):
        """Set frequency range for x-axis"""
        self.plot_widget.setXRange(
            center_freq - span/2,
            center_freq + span/2,
            padding=0
        )

    def set_power_range(self, min_db: float = -100, max_db: float = 0):
        """Set power range for y-axis"""
        self.plot_widget.setYRange(min_db, max_db, padding=0)


class WaterfallWidget(QWidget):
    """Waterfall Display Widget"""

    def __init__(self, history_size: int = 500):
        super().__init__()
        self.history_size = history_size
        self.waterfall_data = None
        self.freqs = np.array([])
        self.center_freq = 0

        self.init_ui()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()

        # Create image view
        self.image_view = pg.ImageView()
        self.image_view.ui.roiBtn.hide()
        self.image_view.ui.menuBtn.hide()

        # Set colormap
        self.set_colormap('viridis')

        layout.addWidget(self.image_view)

        # Controls
        controls_layout = QHBoxLayout()

        controls_layout.addWidget(QLabel("Dynamic Range:"))
        self.range_slider = QSlider(Qt.Orientation.Horizontal)
        self.range_slider.setRange(20, 120)
        self.range_slider.setValue(80)
        self.range_slider.valueChanged.connect(self.update_display)
        controls_layout.addWidget(self.range_slider)

        self.range_label = QLabel("80 dB")
        controls_layout.addWidget(self.range_label)

        layout.addLayout(controls_layout)

        self.setLayout(layout)

    def set_colormap(self, name: str = 'viridis'):
        """
        Set colormap for waterfall

        Args:
            name: Colormap name ('viridis', 'plasma', 'inferno', 'magma', 'turbo', 'jet')
        """
        # PyQtGraph color maps
        colormaps = {
            'viridis': pg.colormap.get('viridis'),
            'plasma': pg.colormap.get('plasma'),
            'inferno': pg.colormap.get('inferno'),
            'magma': pg.colormap.get('magma'),
            'turbo': pg.colormap.get('turbo'),
            'jet': pg.colormap.get('CET-L9')
        }

        cmap = colormaps.get(name, colormaps['viridis'])
        self.image_view.setColorMap(cmap)

    def update_waterfall(self, waterfall_data: np.ndarray,
                        freqs: np.ndarray = None,
                        center_freq: float = 0):
        """
        Update waterfall display

        Args:
            waterfall_data: 2D array (time x frequency)
            freqs: Frequency array
            center_freq: Center frequency in Hz
        """
        if waterfall_data is None or len(waterfall_data) == 0:
            return

        self.waterfall_data = waterfall_data
        if freqs is not None:
            self.freqs = freqs
        self.center_freq = center_freq

        self.update_display()

    def update_display(self):
        """Update the image display with current data and settings"""
        if self.waterfall_data is None or len(self.waterfall_data) == 0:
            return

        # Get dynamic range setting
        dynamic_range = self.range_slider.value()
        self.range_label.setText(f"{dynamic_range} dB")

        # Normalize data for display
        data = self.waterfall_data.copy()

        # Set levels based on dynamic range
        max_val = np.max(data)
        min_val = max_val - dynamic_range

        # Update image
        self.image_view.setImage(
            data.T,  # Transpose: frequency on y-axis, time on x-axis
            autoRange=False,
            autoLevels=False,
            levels=(min_val, max_val)
        )

        # Set axis labels
        if len(self.freqs) > 0:
            # Frequency scale (MHz)
            freq_mhz = (self.freqs + self.center_freq) / 1e6
            self.image_view.setLabel('left', 'Frequency', units='MHz')

    def clear(self):
        """Clear waterfall display"""
        self.waterfall_data = None
        self.image_view.clear()


class CombinedSpectrumWidget(QWidget):
    """Combined Spectrum + Waterfall Widget"""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()

        # Spectrum analyzer (top)
        self.spectrum = SpectrumWidget()
        layout.addWidget(self.spectrum, stretch=2)

        # Waterfall (bottom)
        self.waterfall = WaterfallWidget()
        layout.addWidget(self.waterfall, stretch=3)

        self.setLayout(layout)
        layout.setSpacing(5)
        layout.setContentsMargins(0, 0, 0, 0)

    def update_data(self, freqs: np.ndarray, power_db: np.ndarray,
                   waterfall_data: np.ndarray, center_freq: float):
        """
        Update both spectrum and waterfall

        Args:
            freqs: Frequency array (Hz, relative to center)
            power_db: Power in dB
            waterfall_data: 2D waterfall array
            center_freq: Center frequency in Hz
        """
        # Update spectrum
        self.spectrum.update_spectrum(freqs, power_db, center_freq)

        # Update waterfall
        self.waterfall.update_waterfall(waterfall_data, freqs, center_freq)

    def set_frequency_range(self, center_freq: float, span: float):
        """Set frequency range"""
        self.spectrum.set_frequency_range(center_freq, span)

    def set_power_range(self, min_db: float = -100, max_db: float = 0):
        """Set power range"""
        self.spectrum.set_power_range(min_db, max_db)

    def set_colormap(self, name: str):
        """Set waterfall colormap"""
        self.waterfall.set_colormap(name)

    def clear(self):
        """Clear all displays"""
        self.waterfall.clear()
