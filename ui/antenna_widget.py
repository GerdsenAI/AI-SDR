#!/usr/bin/env python3
"""
Antenna Calculator Widget with Visual Display
Shows antenna dimensions and visual diagrams
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QComboBox, QDoubleSpinBox, QPushButton,
                             QTextEdit, QGroupBox, QGridLayout)
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QPainterPath
from PyQt6.QtSvgWidgets import QSvgWidget
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.antenna_calculator import AntennaCalculator, AntennaDesign


class AntennaDiagramWidget(QWidget):
    """Widget to draw antenna diagrams"""

    def __init__(self):
        super().__init__()
        self.antenna_design: AntennaDesign = None
        self.setMinimumSize(600, 400)

    def set_antenna(self, design: AntennaDesign):
        """Set antenna design to display"""
        self.antenna_design = design
        self.update()  # Trigger repaint

    def paintEvent(self, event):
        """Draw antenna diagram"""
        if not self.antenna_design:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor(30, 30, 40))

        # Draw based on antenna type
        if "Dipole" in self.antenna_design.name:
            self._draw_dipole(painter)
        elif "Monopole" in self.antenna_design.name or "Ground Plane" in self.antenna_design.name:
            self._draw_monopole(painter)
        elif "Yagi" in self.antenna_design.name:
            self._draw_yagi(painter)
        elif "J-Pole" in self.antenna_design.name:
            self._draw_jpole(painter)
        elif "Loop" in self.antenna_design.name:
            self._draw_loop(painter)

    def _draw_dipole(self, painter: QPainter):
        """Draw dipole antenna diagram"""
        width = self.width()
        height = self.height()
        center_x = width / 2
        center_y = height / 2

        # Get element lengths
        element_ft = self.antenna_design.elements['element_1_ft']
        element_in = self.antenna_design.elements['element_1_in']

        # Scale for drawing (fit in widget)
        scale = min(width * 0.8, 400) / 2  # Scale to fit

        # Draw elements
        pen = QPen(QColor(100, 200, 255), 4)
        painter.setPen(pen)

        # Left element
        painter.drawLine(int(center_x - scale), int(center_y),
                        int(center_x - 5), int(center_y))

        # Right element
        painter.drawLine(int(center_x + 5), int(center_y),
                        int(center_x + scale), int(center_y))

        # Feedpoint
        pen = QPen(QColor(255, 100, 100), 6)
        painter.setPen(pen)
        painter.drawEllipse(int(center_x - 8), int(center_y - 8), 16, 16)

        # Dimension lines
        pen = QPen(QColor(200, 200, 200), 1, Qt.PenStyle.DashLine)
        painter.setPen(pen)

        # Top dimension line (full length)
        y_dim = center_y - 60
        painter.drawLine(int(center_x - scale), int(y_dim),
                        int(center_x + scale), int(y_dim))

        # Arrowheads
        self._draw_arrow(painter, center_x - scale, y_dim, -1, 0)
        self._draw_arrow(painter, center_x + scale, y_dim, 1, 0)

        # Labels
        font = QFont("Arial", 12, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 100))

        # Total length
        total_text = f"Total: {self.antenna_design.total_length_ft:.2f} ft ({self.antenna_design.total_length_in:.1f} in)"
        painter.drawText(int(center_x - 100), int(y_dim - 10), total_text)

        # Element length
        element_text = f"Each element: {element_ft:.2f} ft ({element_in:.1f} in)"
        painter.drawText(int(center_x - 120), int(center_y + 40), element_text)

        # Feedpoint label
        painter.drawText(int(center_x - 50), int(center_y - 20), "Feedpoint")

        # Frequency and band info
        painter.setPen(QColor(150, 255, 150))
        freq_text = f"{self.antenna_design.frequency_mhz:.3f} MHz"
        painter.drawText(20, 30, freq_text)

        # Impedance and gain
        painter.setPen(QColor(200, 200, 200))
        imp_text = f"Impedance: {self.antenna_design.impedance_ohms}Ω | Gain: {self.antenna_design.gain_dbi:.1f} dBi"
        painter.drawText(20, height - 20, imp_text)

    def _draw_monopole(self, painter: QPainter):
        """Draw monopole/ground plane antenna"""
        width = self.width()
        height = self.height()
        center_x = width / 2
        center_y = height * 0.7

        # Get dimensions
        vertical_ft = self.antenna_design.elements['vertical_element_ft']
        vertical_in = self.antenna_design.elements['vertical_element_in']
        radial_ft = self.antenna_design.elements['radials_ft']

        # Scale
        scale_v = min(height * 0.4, 200)
        scale_r = min(width * 0.3, 150)

        # Draw vertical element
        pen = QPen(QColor(100, 200, 255), 4)
        painter.setPen(pen)
        painter.drawLine(int(center_x), int(center_y),
                        int(center_x), int(center_y - scale_v))

        # Draw ground plane radials (4 radials at 90° intervals)
        pen = QPen(QColor(255, 200, 100), 3)
        painter.setPen(pen)

        # Radial angles (viewed from above projection)
        radials = [
            (center_x + scale_r, center_y),  # Right
            (center_x - scale_r, center_y),  # Left
            (center_x, center_y + scale_r * 0.3),  # Forward
            (center_x, center_y - scale_r * 0.3)   # Back
        ]

        for rx, ry in radials:
            painter.drawLine(int(center_x), int(center_y), int(rx), int(ry))

        # Ground plane base
        pen = QPen(QColor(150, 150, 150), 2)
        painter.setPen(pen)
        painter.drawEllipse(int(center_x - 10), int(center_y - 10), 20, 20)

        # Dimension lines
        pen = QPen(QColor(200, 200, 200), 1, Qt.PenStyle.DashLine)
        painter.setPen(pen)

        # Vertical dimension
        x_dim = center_x + 80
        painter.drawLine(int(x_dim), int(center_y),
                        int(x_dim), int(center_y - scale_v))
        self._draw_arrow(painter, x_dim, center_y, 0, 1)
        self._draw_arrow(painter, x_dim, center_y - scale_v, 0, -1)

        # Labels
        font = QFont("Arial", 12, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 100))

        # Vertical element
        vert_text = f"Vertical: {vertical_ft:.2f} ft ({vertical_in:.1f} in)"
        painter.drawText(int(x_dim + 15), int(center_y - scale_v/2), vert_text)

        # Radials
        rad_text = f"Radials (×4): {radial_ft:.2f} ft"
        painter.drawText(int(center_x - 100), int(center_y + 80), rad_text)

        # Frequency
        painter.setPen(QColor(150, 255, 150))
        freq_text = f"{self.antenna_design.frequency_mhz:.3f} MHz"
        painter.drawText(20, 30, freq_text)

        # Info
        painter.setPen(QColor(200, 200, 200))
        info = f"Impedance: {self.antenna_design.impedance_ohms}Ω | Gain: {self.antenna_design.gain_dbi:.1f} dBi | Omnidirectional"
        painter.drawText(20, height - 20, info)

    def _draw_yagi(self, painter: QPainter):
        """Draw Yagi antenna"""
        width = self.width()
        height = self.height()
        center_x = width / 2
        center_y = height / 2

        # Get dimensions
        reflector = self.antenna_design.elements['reflector_ft']
        driven = self.antenna_design.elements['driven_ft']
        director = self.antenna_design.elements['director_ft']
        boom = self.antenna_design.elements['boom_length_ft']
        num_directors = int(self.antenna_design.elements['num_directors'])

        # Scale
        scale_h = min(width * 0.7, 400)
        scale_v = min(height * 0.15, 80)

        # Draw boom
        pen = QPen(QColor(150, 150, 150), 3)
        painter.setPen(pen)
        boom_y = center_y
        painter.drawLine(int(center_x - scale_h/2), int(boom_y),
                        int(center_x + scale_h/2), int(boom_y))

        # Draw elements
        # Reflector (back)
        pen = QPen(QColor(255, 100, 100), 4)
        painter.setPen(pen)
        ref_x = center_x - scale_h/2 + 40
        painter.drawLine(int(ref_x), int(boom_y - scale_v),
                        int(ref_x), int(boom_y + scale_v))

        # Driven element (middle)
        pen = QPen(QColor(100, 255, 100), 4)
        painter.setPen(pen)
        drv_x = center_x - scale_h/4
        painter.drawLine(int(drv_x), int(boom_y - scale_v * 0.9),
                        int(drv_x), int(boom_y + scale_v * 0.9))

        # Directors (front)
        pen = QPen(QColor(100, 200, 255), 3)
        painter.setPen(pen)
        dir_spacing = (scale_h/2 - 100) / max(num_directors, 1)
        for i in range(num_directors):
            dir_x = drv_x + (i + 1) * dir_spacing
            painter.drawLine(int(dir_x), int(boom_y - scale_v * 0.8),
                            int(dir_x), int(boom_y + scale_v * 0.8))

        # Labels
        font = QFont("Arial", 11, QFont.Weight.Bold)
        painter.setFont(font)

        # Element labels
        painter.setPen(QColor(255, 100, 100))
        painter.drawText(int(ref_x - 30), int(boom_y - scale_v - 10), "Reflector")

        painter.setPen(QColor(100, 255, 100))
        painter.drawText(int(drv_x - 25), int(boom_y + scale_v + 25), "Driven")

        painter.setPen(QColor(100, 200, 255))
        painter.drawText(int(center_x + scale_h/4), int(boom_y + scale_v + 25), "Director(s)")

        # Direction arrow
        pen = QPen(QColor(255, 255, 100), 3)
        painter.setPen(pen)
        arrow_y = center_y - height * 0.3
        painter.drawLine(int(center_x - 50), int(arrow_y),
                        int(center_x + 100), int(arrow_y))
        self._draw_arrow(painter, center_x + 100, arrow_y, 1, 0, size=15)

        painter.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        painter.drawText(int(center_x + 110), int(arrow_y + 5), "MAIN BEAM")

        # Dimensions
        painter.setPen(QColor(255, 255, 150))
        painter.setFont(QFont("Arial", 10))
        painter.drawText(int(ref_x - 60), int(center_y), f"R: {reflector:.2f}ft")
        painter.drawText(int(drv_x - 50), int(center_y + 15), f"D: {driven:.2f}ft")

        # Info
        painter.setPen(QColor(200, 200, 200))
        painter.setFont(QFont("Arial", 11))
        info = f"Boom: {boom:.2f}ft | Gain: {self.antenna_design.gain_dbi:.1f} dBi | Beamwidth: {self.antenna_design.beamwidth_deg}°"
        painter.drawText(20, height - 20, info)

        # Frequency
        painter.setPen(QColor(150, 255, 150))
        painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        freq_text = f"{self.antenna_design.frequency_mhz:.3f} MHz"
        painter.drawText(20, 30, freq_text)

    def _draw_jpole(self, painter: QPainter):
        """Draw J-Pole antenna"""
        width = self.width()
        height = self.height()
        center_x = width / 2
        bottom_y = height * 0.8

        # Get dimensions
        radiator_ft = self.antenna_design.elements['radiator_ft']
        stub_ft = self.antenna_design.elements['stub_ft']

        # Scale
        scale = min(height * 0.6, 250)
        radiator_h = scale * 0.67
        stub_h = scale * 0.33

        # Draw main radiator (right side)
        pen = QPen(QColor(100, 200, 255), 4)
        painter.setPen(pen)
        painter.drawLine(int(center_x + 20), int(bottom_y),
                        int(center_x + 20), int(bottom_y - radiator_h - stub_h))

        # Draw matching stub (left side, shorter)
        painter.drawLine(int(center_x - 20), int(bottom_y),
                        int(center_x - 20), int(bottom_y - stub_h))

        # Draw bottom connection
        painter.drawLine(int(center_x - 20), int(bottom_y),
                        int(center_x + 20), int(bottom_y))

        # Feedpoint
        pen = QPen(QColor(255, 100, 100), 6)
        painter.setPen(pen)
        feed_y = bottom_y - stub_h * 0.75
        painter.drawEllipse(int(center_x - 25), int(feed_y - 5), 10, 10)

        # Labels
        font = QFont("Arial", 12, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 100))

        painter.drawText(int(center_x + 40), int(bottom_y - radiator_h/2),
                        f"Radiator\n{radiator_ft:.2f} ft")
        painter.drawText(int(center_x - 100), int(bottom_y - stub_h/2),
                        f"Stub\n{stub_ft:.2f} ft")
        painter.drawText(int(center_x - 100), int(feed_y), "Feedpoint")

        # Info
        painter.setPen(QColor(200, 200, 200))
        info = f"{self.antenna_design.frequency_mhz:.3f} MHz | {self.antenna_design.impedance_ohms}Ω | Vertical polarization"
        painter.drawText(20, height - 20, info)

    def _draw_loop(self, painter: QPainter):
        """Draw loop antenna"""
        width = self.width()
        height = self.height()
        center_x = width / 2
        center_y = height / 2

        # Get dimensions
        side_ft = self.antenna_design.elements['side_length_ft']

        # Scale
        size = min(width, height) * 0.5

        # Draw square loop
        pen = QPen(QColor(100, 200, 255), 4)
        painter.setPen(pen)

        rect = QRectF(center_x - size/2, center_y - size/2, size, size)
        painter.drawRect(rect)

        # Feedpoint (bottom center)
        pen = QPen(QColor(255, 100, 100), 6)
        painter.setPen(pen)
        painter.drawEllipse(int(center_x - 8), int(center_y + size/2 - 8), 16, 16)

        # Dimension labels
        font = QFont("Arial", 12, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 100))

        painter.drawText(int(center_x - 100), int(center_y - size/2 - 15),
                        f"{side_ft:.2f} ft")
        painter.drawText(int(center_x + size/2 + 15), int(center_y),
                        f"{side_ft:.2f} ft")

        # Info
        painter.setPen(QColor(200, 200, 200))
        info = f"{self.antenna_design.frequency_mhz:.3f} MHz | Circumference: {self.antenna_design.total_length_ft:.2f} ft"
        painter.drawText(20, height - 20, info)

    def _draw_arrow(self, painter: QPainter, x, y, dx, dy, size=8):
        """Draw an arrowhead"""
        # Save current pen
        pen = painter.pen()

        # Draw arrowhead
        if dx != 0:  # Horizontal arrow
            points = [
                (x, y),
                (x - dx * size, y - size/2),
                (x - dx * size, y + size/2)
            ]
        else:  # Vertical arrow
            points = [
                (x, y),
                (x - size/2, y - dy * size),
                (x + size/2, y - dy * size)
            ]

        path = QPainterPath()
        path.moveTo(points[0][0], points[0][1])
        path.lineTo(points[1][0], points[1][1])
        path.lineTo(points[2][0], points[2][1])
        path.closeSubpath()

        painter.fillPath(path, pen.color())


class AntennaCalculatorWidget(QWidget):
    """Complete antenna calculator widget"""

    def __init__(self):
        super().__init__()
        self.calculator = AntennaCalculator()
        self.init_ui()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()

        # Input controls
        controls_group = QGroupBox("Antenna Designer")
        controls_layout = QGridLayout()

        # Frequency input
        controls_layout.addWidget(QLabel("Frequency (MHz):"), 0, 0)
        self.freq_input = QDoubleSpinBox()
        self.freq_input.setRange(0.1, 6000)
        self.freq_input.setValue(146.0)  # 2m ham band
        self.freq_input.setDecimals(3)
        self.freq_input.setSingleStep(0.1)
        controls_layout.addWidget(self.freq_input, 0, 1)

        # Antenna type
        controls_layout.addWidget(QLabel("Antenna Type:"), 1, 0)
        self.type_combo = QComboBox()
        self.type_combo.addItems([
            "Half-Wave Dipole",
            "Quarter-Wave Monopole (Ground Plane)",
            "3-Element Yagi",
            "5-Element Yagi",
            "J-Pole",
            "Full-Wave Loop"
        ])
        controls_layout.addWidget(self.type_combo, 1, 1)

        # Calculate button
        self.calc_button = QPushButton("Calculate & Visualize")
        self.calc_button.clicked.connect(self.calculate_antenna)
        controls_layout.addWidget(self.calc_button, 2, 0, 1, 2)

        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)

        # Diagram
        self.diagram = AntennaDiagramWidget()
        layout.addWidget(self.diagram, stretch=3)

        # Results text
        results_group = QGroupBox("Antenna Specifications")
        results_layout = QVBoxLayout()

        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMaximumHeight(150)
        results_layout.addWidget(self.results_text)

        results_group.setLayout(results_layout)
        layout.addWidget(results_group, stretch=1)

        self.setLayout(layout)

        # Calculate initial antenna
        self.calculate_antenna()

    def calculate_antenna(self):
        """Calculate antenna and update display"""
        freq = self.freq_input.value()
        antenna_type = self.type_combo.currentText()

        # Calculate based on type
        if "Dipole" in antenna_type:
            design = self.calculator.dipole(freq)
        elif "Monopole" in antenna_type or "Ground Plane" in antenna_type:
            design = self.calculator.monopole(freq)
        elif "3-Element Yagi" in antenna_type:
            design = self.calculator.yagi(freq, 3)
        elif "5-Element Yagi" in antenna_type:
            design = self.calculator.yagi(freq, 5)
        elif "J-Pole" in antenna_type:
            design = self.calculator.j_pole(freq)
        elif "Loop" in antenna_type:
            design = self.calculator.loop(freq)
        else:
            design = self.calculator.dipole(freq)

        # Update diagram
        self.diagram.set_antenna(design)

        # Update results text
        band = self.calculator.get_band_name(freq)
        wire_gauge = self.calculator.get_recommended_wire_gauge(freq)

        results = f"""<h3>{design.name}</h3>
<p><b>Frequency:</b> {design.frequency_mhz:.3f} MHz ({band})</p>
<p><b>Wavelength:</b> {design.wavelength_m:.3f} m ({design.wavelength_m * 3.28084:.2f} ft)</p>
<hr>
<p><b>Total Length:</b></p>
<ul>
<li>{design.total_length_m:.3f} meters</li>
<li>{design.total_length_ft:.2f} feet</li>
<li>{design.total_length_in:.1f} inches</li>
</ul>
<p><b>Electrical Characteristics:</b></p>
<ul>
<li>Impedance: {design.impedance_ohms} Ω</li>
<li>Gain: {design.gain_dbi:.1f} dBi</li>
<li>Beamwidth: {design.beamwidth_deg}°</li>
</ul>
<p><b>Construction:</b></p>
<ul>
<li>Recommended wire gauge: {wire_gauge} AWG</li>
<li>Wire type: Copper (solid or stranded)</li>
</ul>
<hr>
<p>{design.description}</p>
"""

        self.results_text.setHtml(results)
