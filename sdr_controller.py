#!/usr/bin/env python3
"""
SDR Controller Module - Handles RTL-SDR hardware control
"""
import asyncio
import numpy as np
from rtlsdr import RtlSdr
import threading
import json
from datetime import datetime
import os
import logging

# Configure logging
logger = logging.getLogger(__name__)

class SDRController:
    def __init__(self):
        self.sdr = None
        self.is_running = False
        self.current_frequency = 100.0e6  # Default 100 MHz
        self.sample_rate = 2.048e6  # 2.048 MHz
        self.gain = 'auto'
        self.recordings = []
        self.recording_thread = None
        self.signal_strength = 0
        self.lock = threading.Lock()
        logger.info("SDRController initialized")
        
    def initialize(self):
        """Initialize RTL-SDR device"""
        try:
            logger.info("Initializing RTL-SDR device")
            self.sdr = RtlSdr()
            self.sdr.sample_rate = self.sample_rate
            self.sdr.center_freq = self.current_frequency
            self.sdr.gain = self.gain
            logger.info(f"SDR initialized: freq={self.current_frequency/1e6:.3f}MHz, rate={self.sample_rate/1e6:.3f}MHz")
            return True, "SDR initialized successfully"
        except Exception as e:
            logger.error(f"Failed to initialize SDR: {e}")
            return False, f"Failed to initialize SDR: {str(e)}"
    
    def close(self):
        """Close SDR device"""
        if self.sdr:
            logger.info("Closing SDR device")
            self.sdr.close()
            self.sdr = None
            logger.info("SDR device closed")
    
    def set_frequency(self, freq_mhz):
        """Set frequency in MHz"""
        try:
            freq_hz = freq_mhz * 1e6
            with self.lock:
                if self.sdr:
                    self.sdr.center_freq = freq_hz
                    self.current_frequency = freq_hz
                    logger.info(f"Frequency set to {freq_mhz} MHz")
            return True, f"Frequency set to {freq_mhz} MHz"
        except Exception as e:
            logger.error(f"Failed to set frequency to {freq_mhz} MHz: {e}")
            return False, f"Failed to set frequency: {str(e)}"
    
    def set_gain(self, gain_value):
        """Set gain (auto or 0-50)"""
        try:
            with self.lock:
                if self.sdr:
                    self.sdr.gain = gain_value
                    self.gain = gain_value
            return True, f"Gain set to {gain_value}"
        except Exception as e:
            return False, f"Failed to set gain: {str(e)}"
    
    def get_signal_strength(self):
        """Get current signal strength in dBm"""
        try:
            if self.sdr:
                samples = self.sdr.read_samples(256)
                # Calculate power in dBm
                power = np.mean(np.abs(samples)**2)
                if power > 0:
                    self.signal_strength = 10 * np.log10(power) - 30
                else:
                    self.signal_strength = -100
            return self.signal_strength
        except:
            return -100
    
    def scan_frequencies(self, start_mhz, end_mhz, step_mhz=0.1):
        """Scan frequency range and return signal strengths"""
        results = []
        logger.info(f"Starting scan from {start_mhz} to {end_mhz} MHz, step {step_mhz}")
        try:
            for freq in np.arange(start_mhz, end_mhz, step_mhz):
                self.set_frequency(freq)
                time.sleep(0.05)  # Let tuner settle
                strength = self.get_signal_strength()
                results.append({
                    'frequency': freq,
                    'strength': strength
                })
            logger.info(f"Scan complete: {len(results)} frequencies scanned")
        except Exception as e:
            logger.error(f"Scan error: {e}")
        return results
    
    def start_recording(self, duration=10, filename=None):
        """Start recording IQ samples"""
        if self.recording_thread and self.recording_thread.is_alive():
            logger.warning("Recording already in progress")
            return False, "Recording already in progress"
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"/opt/ai-sdr/recordings/recording_{timestamp}.iq"
        
        os.makedirs("/opt/ai-sdr/recordings", exist_ok=True)
        logger.info(f"Starting recording: {duration}s to {filename}")
        
        def record():
            try:
                samples = self.sdr.read_samples(int(self.sample_rate * duration))
                samples.tofile(filename)
                self.recordings.append({
                    'filename': filename,
                    'frequency': self.current_frequency / 1e6,
                    'timestamp': datetime.now().isoformat(),
                    'duration': duration
                })
                logger.info(f"Recording complete: {filename}")
            except Exception as e:
                logger.error(f"Recording error: {e}")
        
        self.recording_thread = threading.Thread(target=record)
        self.recording_thread.start()
        return True, f"Recording started for {duration} seconds"
    
    def get_status(self):
        """Get current SDR status"""
        return {
            'connected': self.sdr is not None,
            'frequency_mhz': self.current_frequency / 1e6,
            'sample_rate': self.sample_rate,
            'gain': self.gain,
            'signal_strength': self.get_signal_strength(),
            'recording': self.recording_thread and self.recording_thread.is_alive()
        }
    
    def get_device_info(self):
        """Get RTL-SDR device information"""
        if not self.sdr:
            return None
        
        try:
            return {
                'valid_gains': self.sdr.valid_gains_db,
                'sample_rates': [0.25e6, 1.024e6, 1.536e6, 1.92e6, 2.048e6, 2.4e6, 2.56e6],
                'freq_range': {
                    'min_mhz': 24,
                    'max_mhz': 1766
                }
            }
        except:
            return None
    
    def scan_police(self, threshold=-50):
        """Scan Lafayette emergency frequencies for activity"""
        active_channels = []
        for channel in LAFAYETTE_SCANNER:
            self.set_frequency(channel['freq'])
            time.sleep(0.1)  # Let tuner settle
            strength = self.get_signal_strength()
            if strength > threshold:
                active_channels.append({
                    'frequency': channel['freq'],
                    'name': channel['name'],
                    'strength': strength
                })
        return active_channels

# Preset frequencies for common services
FREQUENCY_PRESETS = {
    'fm_radio': {'start': 88, 'end': 108, 'name': 'FM Radio'},
    'air_band': {'start': 118, 'end': 137, 'name': 'Aircraft'},
    'marine_vhf': {'start': 156, 'end': 163, 'name': 'Marine VHF'},
    'noaa_weather': {'start': 162.4, 'end': 162.55, 'name': 'NOAA Weather'},
    'ism_433': {'start': 433, 'end': 435, 'name': '433MHz ISM'},
    'ism_868': {'start': 868, 'end': 869, 'name': '868MHz ISM'},
    'ism_915': {'start': 915, 'end': 928, 'name': '915MHz ISM'},
    'ads_b': {'freq': 1090, 'name': 'ADS-B Aircraft'},
    'acars': {'freq': 131.550, 'name': 'ACARS'},
    # Lafayette, LA Emergency Services
    'lafayette_police': {'freq': 155.025, 'name': 'Scott Police Dispatch'},
    'lafayette_fire': {'freq': 154.220, 'name': 'Volunteer Fire Paging'},
    'carencro_vfd': {'freq': 154.085, 'name': 'Carencro VFD'},
    'lafayette_800_police': {'freq': 855.2125, 'name': 'Lafayette Police 800MHz'},
    'lafayette_800_fire': {'freq': 855.4625, 'name': 'Lafayette Fire 800MHz'},
    'lafayette_sheriff': {'freq': 854.9625, 'name': 'Lafayette Parish Sheriff'},
    'ul_police': {'freq': 866.5125, 'name': 'UL Lafayette Police'},
    'emergency_ops': {'freq': 866.0125, 'name': 'Emergency Operations'}
}

# Lafayette emergency frequencies for scanning
LAFAYETTE_SCANNER = [
    {'freq': 155.025, 'name': 'Scott Police'},
    {'freq': 154.220, 'name': 'Fire Paging'},
    {'freq': 154.085, 'name': 'Carencro VFD'},
    {'freq': 855.2125, 'name': 'Lafayette Police'},
    {'freq': 855.4625, 'name': 'Lafayette Fire'},
    {'freq': 854.9625, 'name': 'Parish Sheriff'},
    {'freq': 866.5125, 'name': 'UL Police'},
    {'freq': 866.0125, 'name': 'Emergency Ops'}
]

import time