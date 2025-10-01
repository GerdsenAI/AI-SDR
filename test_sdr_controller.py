#!/usr/bin/env python3
"""
Unit tests for SDR Controller
"""
import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestSDRController(unittest.TestCase):
    """Test cases for SDR Controller"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Mock the RtlSdr import
        self.rtlsdr_mock = MagicMock()
        sys.modules['rtlsdr'] = self.rtlsdr_mock
        
        # Import after mocking
        from sdr_controller import SDRController
        self.SDRController = SDRController
        self.controller = SDRController()
    
    def test_initialization(self):
        """Test SDR controller initialization"""
        self.assertIsNone(self.controller.sdr)
        self.assertFalse(self.controller.is_running)
        self.assertEqual(self.controller.current_frequency, 100.0e6)
        self.assertEqual(self.controller.sample_rate, 2.048e6)
        self.assertEqual(self.controller.gain, 'auto')
        self.assertEqual(len(self.controller.recordings), 0)
    
    @patch('sdr_controller.RtlSdr')
    def test_initialize_success(self, mock_rtlsdr):
        """Test successful SDR initialization"""
        mock_sdr_instance = Mock()
        mock_rtlsdr.return_value = mock_sdr_instance
        
        success, message = self.controller.initialize()
        
        self.assertTrue(success)
        self.assertIn('successfully', message)
        self.assertIsNotNone(self.controller.sdr)
    
    @patch('sdr_controller.RtlSdr')
    def test_initialize_failure(self, mock_rtlsdr):
        """Test failed SDR initialization"""
        mock_rtlsdr.side_effect = Exception("Device not found")
        
        success, message = self.controller.initialize()
        
        self.assertFalse(success)
        self.assertIn('Failed', message)
    
    def test_close(self):
        """Test closing SDR device"""
        mock_sdr = Mock()
        self.controller.sdr = mock_sdr
        
        self.controller.close()
        
        mock_sdr.close.assert_called_once()
        self.assertIsNone(self.controller.sdr)
    
    def test_set_frequency(self):
        """Test setting frequency"""
        mock_sdr = Mock()
        self.controller.sdr = mock_sdr
        
        freq_mhz = 100.5
        success, message = self.controller.set_frequency(freq_mhz)
        
        self.assertTrue(success)
        self.assertEqual(self.controller.current_frequency, freq_mhz * 1e6)
    
    def test_set_frequency_no_device(self):
        """Test setting frequency without device"""
        self.controller.sdr = None
        
        success, message = self.controller.set_frequency(100.5)
        
        # Should succeed but not actually set hardware
        self.assertTrue(success)
    
    def test_set_gain(self):
        """Test setting gain"""
        mock_sdr = Mock()
        self.controller.sdr = mock_sdr
        
        success, message = self.controller.set_gain(30)
        
        self.assertTrue(success)
        self.assertEqual(self.controller.gain, 30)
    
    def test_set_gain_auto(self):
        """Test setting auto gain"""
        mock_sdr = Mock()
        self.controller.sdr = mock_sdr
        
        success, message = self.controller.set_gain('auto')
        
        self.assertTrue(success)
        self.assertEqual(self.controller.gain, 'auto')
    
    @patch('numpy.mean')
    @patch('numpy.log10')
    def test_get_signal_strength(self, mock_log10, mock_mean):
        """Test getting signal strength"""
        mock_sdr = Mock()
        mock_sdr.read_samples.return_value = [1+1j, 2+2j, 3+3j]
        self.controller.sdr = mock_sdr
        
        mock_mean.return_value = 0.5
        mock_log10.return_value = -20
        
        strength = self.controller.get_signal_strength()
        
        self.assertIsInstance(strength, (int, float))
    
    def test_get_signal_strength_no_device(self):
        """Test getting signal strength without device"""
        self.controller.sdr = None
        
        strength = self.controller.get_signal_strength()
        
        self.assertEqual(strength, -100)
    
    def test_get_status(self):
        """Test getting device status"""
        status = self.controller.get_status()
        
        self.assertIsInstance(status, dict)
        self.assertIn('connected', status)
        self.assertIn('frequency_mhz', status)
        self.assertIn('sample_rate', status)
        self.assertIn('gain', status)
        self.assertIn('signal_strength', status)
        self.assertIn('recording', status)
    
    def test_get_device_info_no_device(self):
        """Test getting device info without connected device"""
        self.controller.sdr = None
        
        info = self.controller.get_device_info()
        
        self.assertIsNone(info)
    
    @patch('os.makedirs')
    def test_start_recording(self, mock_makedirs):
        """Test starting a recording"""
        mock_sdr = Mock()
        mock_sdr.read_samples.return_value = [1+1j, 2+2j, 3+3j]
        self.controller.sdr = mock_sdr
        self.controller.sample_rate = 2.048e6
        
        success, message = self.controller.start_recording(duration=1)
        
        self.assertTrue(success)
        self.assertIn('Recording started', message)
    
    def test_start_recording_already_in_progress(self):
        """Test starting recording when one is already in progress"""
        mock_thread = Mock()
        mock_thread.is_alive.return_value = True
        self.controller.recording_thread = mock_thread
        
        success, message = self.controller.start_recording()
        
        self.assertFalse(success)
        self.assertIn('already in progress', message)


class TestFrequencyPresets(unittest.TestCase):
    """Test frequency presets"""
    
    def test_presets_exist(self):
        """Test that frequency presets are defined"""
        from sdr_controller import FREQUENCY_PRESETS
        
        self.assertIsInstance(FREQUENCY_PRESETS, dict)
        self.assertGreater(len(FREQUENCY_PRESETS), 0)
    
    def test_preset_structure(self):
        """Test that presets have correct structure"""
        from sdr_controller import FREQUENCY_PRESETS
        
        for name, preset in FREQUENCY_PRESETS.items():
            self.assertIsInstance(preset, dict)
            self.assertIn('name', preset)
            # Should have either 'freq' or 'start'/'end'
            self.assertTrue('freq' in preset or ('start' in preset and 'end' in preset))
    
    def test_lafayette_scanner_presets(self):
        """Test Lafayette emergency scanner presets"""
        from sdr_controller import LAFAYETTE_SCANNER
        
        self.assertIsInstance(LAFAYETTE_SCANNER, list)
        self.assertGreater(len(LAFAYETTE_SCANNER), 0)
        
        for channel in LAFAYETTE_SCANNER:
            self.assertIn('freq', channel)
            self.assertIn('name', channel)
            self.assertIsInstance(channel['freq'], (int, float))
            self.assertGreater(channel['freq'], 0)


if __name__ == '__main__':
    unittest.main()
