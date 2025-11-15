#!/usr/bin/env python3
"""
Antenna Calculator with Visual Diagrams
Calculates optimal antenna dimensions for different frequencies and types
"""
import math
from typing import Dict, Tuple, List
from dataclasses import dataclass


@dataclass
class AntennaDesign:
    """Antenna design specifications"""
    name: str
    frequency_mhz: float
    wavelength_m: float
    total_length_m: float
    total_length_ft: float
    total_length_in: float
    elements: Dict[str, float]  # Element dimensions
    description: str
    wire_gauge_awg: int = 14
    impedance_ohms: int = 50
    gain_dbi: float = 0.0
    beamwidth_deg: float = 360.0


class AntennaCalculator:
    """Calculate antenna dimensions for various types"""

    # Speed of light in m/s
    SPEED_OF_LIGHT = 299792458

    # Velocity factors for different materials
    VELOCITY_FACTORS = {
        'copper_wire': 0.95,
        'copper_tube': 0.95,
        'aluminum': 0.95,
        'coax_rg58': 0.66,
        'coax_rg213': 0.66,
        'coax_lmr400': 0.85,
        '450_ladder_line': 0.91,
        '300_twin_lead': 0.82
    }

    def __init__(self, velocity_factor: float = 0.95):
        """
        Initialize antenna calculator

        Args:
            velocity_factor: Velocity factor (0.95 for wire antennas)
        """
        self.velocity_factor = velocity_factor

    def wavelength(self, frequency_mhz: float) -> float:
        """
        Calculate wavelength in meters

        Args:
            frequency_mhz: Frequency in MHz

        Returns:
            Wavelength in meters
        """
        frequency_hz = frequency_mhz * 1e6
        return (self.SPEED_OF_LIGHT / frequency_hz) * self.velocity_factor

    def dipole(self, frequency_mhz: float) -> AntennaDesign:
        """
        Calculate half-wave dipole antenna

        Formula: Length (ft) = 468 / frequency_mhz (with VF correction)
        """
        # Classic formula: 468 / freq for feet (includes VF ~0.95)
        length_ft = 468 / frequency_mhz
        length_m = length_ft * 0.3048
        length_in = length_ft * 12

        # Each element is 1/4 wavelength
        element_length_m = length_m / 2
        element_length_ft = length_ft / 2
        element_length_in = element_length_ft * 12

        wavelength_m = self.wavelength(frequency_mhz)

        return AntennaDesign(
            name="Half-Wave Dipole",
            frequency_mhz=frequency_mhz,
            wavelength_m=wavelength_m,
            total_length_m=length_m,
            total_length_ft=length_ft,
            total_length_in=length_in,
            elements={
                'element_1': element_length_m,
                'element_2': element_length_m,
                'element_1_ft': element_length_ft,
                'element_2_ft': element_length_ft,
                'element_1_in': element_length_in,
                'element_2_in': element_length_in,
                'feedpoint_gap': 0.01  # 1cm gap at feedpoint
            },
            description=f"Classic half-wave dipole. Two equal elements of {element_length_ft:.2f} ft ({element_length_in:.1f} in) each. Mount horizontally or vertically. Omnidirectional in plane perpendicular to elements.",
            impedance_ohms=73,
            gain_dbi=2.15,
            beamwidth_deg=78
        )

    def monopole(self, frequency_mhz: float) -> AntennaDesign:
        """
        Calculate quarter-wave monopole (ground plane) antenna

        Formula: Length (ft) = 234 / frequency_mhz
        """
        length_ft = 234 / frequency_mhz
        length_m = length_ft * 0.3048
        length_in = length_ft * 12

        # Radials typically 1/4 wavelength, need 4 minimum
        radial_length_m = length_m
        radial_length_ft = length_ft
        radial_length_in = length_in

        wavelength_m = self.wavelength(frequency_mhz)

        return AntennaDesign(
            name="Quarter-Wave Monopole (Ground Plane)",
            frequency_mhz=frequency_mhz,
            wavelength_m=wavelength_m,
            total_length_m=length_m,
            total_length_ft=length_ft,
            total_length_in=length_in,
            elements={
                'vertical_element': length_m,
                'vertical_element_ft': length_ft,
                'vertical_element_in': length_in,
                'radial_1': radial_length_m,
                'radial_2': radial_length_m,
                'radial_3': radial_length_m,
                'radial_4': radial_length_m,
                'radials_ft': radial_length_ft,
                'radials_in': radial_length_in,
                'radial_angle': 90  # degrees below horizontal (elevated GP)
            },
            description=f"Quarter-wave vertical with ground plane. Vertical element: {length_ft:.2f} ft ({length_in:.1f} in). Four radials at 90° intervals, each {radial_length_ft:.2f} ft. Omnidirectional horizontal pattern.",
            impedance_ohms=36,
            gain_dbi=5.19,  # With elevated ground plane
            beamwidth_deg=360  # Horizontal
        )

    def yagi(self, frequency_mhz: float, elements: int = 3) -> AntennaDesign:
        """
        Calculate Yagi antenna (simplified 3-element design)

        Args:
            frequency_mhz: Frequency in MHz
            elements: Number of elements (3, 5, or 7)
        """
        wavelength_m = self.wavelength(frequency_mhz)
        wavelength_ft = wavelength_m * 3.28084

        # Simplified Yagi design (3 elements: reflector, driven, director)
        # Reflector: ~0.5λ, Driven: ~0.47λ, Director: ~0.44λ

        reflector_m = 0.5 * wavelength_m
        driven_m = 0.47 * wavelength_m
        director_m = 0.44 * wavelength_m

        # Spacing (typical)
        reflector_spacing_m = 0.25 * wavelength_m  # Behind driven
        director_spacing_m = 0.2 * wavelength_m  # In front of driven

        total_boom_m = reflector_spacing_m + director_spacing_m * (elements - 2)
        total_boom_ft = total_boom_m * 3.28084

        gain_dbi = 7.0 + (elements - 3) * 1.5  # Approximate

        return AntennaDesign(
            name=f"{elements}-Element Yagi",
            frequency_mhz=frequency_mhz,
            wavelength_m=wavelength_m,
            total_length_m=reflector_m,  # Longest element
            total_length_ft=reflector_m * 3.28084,
            total_length_in=reflector_m * 39.3701,
            elements={
                'reflector': reflector_m,
                'reflector_ft': reflector_m * 3.28084,
                'reflector_in': reflector_m * 39.3701,
                'driven': driven_m,
                'driven_ft': driven_m * 3.28084,
                'driven_in': driven_m * 39.3701,
                'director': director_m,
                'director_ft': director_m * 3.28084,
                'director_in': director_m * 39.3701,
                'reflector_spacing': reflector_spacing_m,
                'director_spacing': director_spacing_m,
                'boom_length': total_boom_m,
                'boom_length_ft': total_boom_ft,
                'num_directors': elements - 2
            },
            description=f"{elements}-element Yagi beam antenna. Reflector: {reflector_m*3.28084:.2f} ft, Driven: {driven_m*3.28084:.2f} ft, Director(s): {director_m*3.28084:.2f} ft. Boom: {total_boom_ft:.2f} ft. Highly directional.",
            impedance_ohms=50,
            gain_dbi=gain_dbi,
            beamwidth_deg=65 - (elements - 3) * 10
        )

    def j_pole(self, frequency_mhz: float) -> AntennaDesign:
        """Calculate J-Pole antenna"""
        wavelength_m = self.wavelength(frequency_mhz)

        # J-Pole dimensions (quarter-wave matching stub + half-wave radiator)
        radiator_m = 0.5 * wavelength_m
        stub_m = 0.25 * wavelength_m
        total_m = radiator_m + stub_m

        return AntennaDesign(
            name="J-Pole",
            frequency_mhz=frequency_mhz,
            wavelength_m=wavelength_m,
            total_length_m=total_m,
            total_length_ft=total_m * 3.28084,
            total_length_in=total_m * 39.3701,
            elements={
                'radiator': radiator_m,
                'radiator_ft': radiator_m * 3.28084,
                'radiator_in': radiator_m * 39.3701,
                'stub': stub_m,
                'stub_ft': stub_m * 3.28084,
                'stub_in': stub_m * 39.3701,
                'spacing': 0.02  # 2cm spacing between elements
            },
            description=f"J-Pole vertical antenna. Radiator: {radiator_m*3.28084:.2f} ft, Matching stub: {stub_m*3.28084:.2f} ft. Omnidirectional, no ground plane needed.",
            impedance_ohms=50,
            gain_dbi=3.0,
            beamwidth_deg=360
        )

    def loop(self, frequency_mhz: float) -> AntennaDesign:
        """Calculate full-wave loop antenna"""
        wavelength_m = self.wavelength(frequency_mhz)

        # Full-wave loop circumference
        circumference_m = wavelength_m
        circumference_ft = circumference_m * 3.28084

        # For square loop, each side is 1/4 wavelength
        side_m = circumference_m / 4
        side_ft = side_m * 3.28084

        return AntennaDesign(
            name="Full-Wave Loop (Square)",
            frequency_mhz=frequency_mhz,
            wavelength_m=wavelength_m,
            total_length_m=circumference_m,
            total_length_ft=circumference_ft,
            total_length_in=circumference_ft * 12,
            elements={
                'side_length': side_m,
                'side_length_ft': side_ft,
                'side_length_in': side_ft * 12,
                'circumference': circumference_m,
                'circumference_ft': circumference_ft
            },
            description=f"Full-wave square loop. Each side: {side_ft:.2f} ft. Feed at bottom center. Quiet antenna with good signal-to-noise ratio.",
            impedance_ohms=100,
            gain_dbi=3.0,
            beamwidth_deg=90
        )

    def get_recommended_wire_gauge(self, frequency_mhz: float, power_watts: int = 100) -> int:
        """
        Recommend wire gauge (AWG) based on frequency and power

        Args:
            frequency_mhz: Frequency in MHz
            power_watts: Transmit power in watts

        Returns:
            Recommended AWG
        """
        if power_watts <= 100:
            if frequency_mhz < 30:
                return 14  # HF: thicker for efficiency
            elif frequency_mhz < 300:
                return 16  # VHF
            else:
                return 18  # UHF: thinner is OK
        else:
            if frequency_mhz < 30:
                return 12  # HF high power
            elif frequency_mhz < 300:
                return 14  # VHF high power
            else:
                return 16  # UHF high power

    def get_band_name(self, frequency_mhz: float) -> str:
        """Get common name for frequency band"""
        freq = frequency_mhz

        if freq < 0.535:
            return "LF/VLF"
        elif freq < 1.8:
            return "AM Broadcast"
        elif freq < 2.0:
            return "160m (HF)"
        elif freq < 4.0:
            return "80m (HF)"
        elif freq < 5.4:
            return "60m (HF)"
        elif freq < 7.3:
            return "40m (HF)"
        elif freq < 10.15:
            return "30m (HF)"
        elif freq < 14.35:
            return "20m (HF)"
        elif freq < 18.168:
            return "17m (HF)"
        elif freq < 21.45:
            return "15m (HF)"
        elif freq < 24.99:
            return "12m (HF)"
        elif freq < 29.7:
            return "10m (HF)"
        elif freq < 54:
            return "6m"
        elif freq < 88:
            return "VHF Low"
        elif freq < 108:
            return "FM Broadcast"
        elif freq < 137:
            return "Aircraft"
        elif freq < 174:
            return "VHF High / Marine"
        elif freq < 220:
            return "VHF (Ham)"
        elif freq < 400:
            return "UHF (Public Safety)"
        elif freq < 512:
            return "UHF (Ham / TV)"
        elif freq < 806:
            return "UHF (TV)"
        elif freq < 960:
            return "800 MHz (Trunked)"
        elif freq < 1300:
            return "L-Band (GPS/Aviation)"
        elif freq < 1800:
            return "Cellular/PCS"
        else:
            return "Microwave"
