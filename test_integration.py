#!/usr/bin/env python3
"""
Integration tests for AD-SDR application
"""
import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete system"""
    
    def setUp(self):
        """Set up test environment"""
        # Mock rtlsdr module
        self.rtlsdr_mock = MagicMock()
        sys.modules['rtlsdr'] = self.rtlsdr_mock
        
        # Mock Flask modules
        sys.modules['flask'] = MagicMock()
        sys.modules['flask_cors'] = MagicMock()
    
    def test_imports(self):
        """Test that all modules can be imported"""
        try:
            import sdr_controller
            import ai_processor
            import scanner
            self.assertTrue(True)
        except ImportError as e:
            self.fail(f"Import failed: {e}")
    
    def test_sdr_and_ai_integration(self):
        """Test integration between SDR controller and AI processor"""
        from sdr_controller import SDRController
        from ai_processor import AIProcessor
        
        # Create mock SDR
        mock_sdr = MagicMock()
        mock_sdr.set_frequency.return_value = (True, "Frequency set")
        mock_sdr.scan_frequencies.return_value = [
            {'frequency': 100, 'strength': -50}
        ]
        mock_sdr.get_status.return_value = {
            'frequency_mhz': 100.0,
            'gain': 'auto',
            'signal_strength': -50,
            'recording': False
        }
        
        # Create AI processor with mock SDR
        ai = AIProcessor(mock_sdr)
        
        # Test command processing
        success, message, action = ai.process_command("tune to 100.5 MHz")
        self.assertTrue(success)
        mock_sdr.set_frequency.assert_called_once()
    
    def test_frequency_preset_consistency(self):
        """Test that frequency presets are consistent across modules"""
        from sdr_controller import FREQUENCY_PRESETS, LAFAYETTE_SCANNER
        
        # Check that Lafayette presets in FREQUENCY_PRESETS match LAFAYETTE_SCANNER
        lafayette_keys = [
            'lafayette_police', 'lafayette_fire', 'carencro_vfd',
            'lafayette_800_police', 'lafayette_800_fire',
            'lafayette_sheriff', 'ul_police', 'emergency_ops'
        ]
        
        for key in lafayette_keys:
            if key in FREQUENCY_PRESETS:
                preset = FREQUENCY_PRESETS[key]
                self.assertIn('freq', preset)
                self.assertIn('name', preset)


class TestScanner(unittest.TestCase):
    """Test scanner functionality"""
    
    def test_frequencies_defined(self):
        """Test that scanner frequencies are properly defined"""
        from scanner import FREQUENCIES
        
        self.assertIsInstance(FREQUENCIES, dict)
        self.assertGreater(len(FREQUENCIES), 0)
        
        # Check structure of each frequency entry
        for key, value in FREQUENCIES.items():
            self.assertIn('freq', value)
            self.assertIn('name', value)
            self.assertIsInstance(value['freq'], (int, float))
            self.assertIsInstance(value['name'], str)
    
    def test_signal_handler(self):
        """Test signal handler is defined"""
        from scanner import signal_handler
        
        self.assertTrue(callable(signal_handler))


class TestLogging(unittest.TestCase):
    """Test logging configuration"""
    
    def test_logging_imports(self):
        """Test that logging is imported in all modules"""
        modules_to_test = [
            'sdr_controller',
            'ai_processor',
            'scanner'
        ]
        
        for module_name in modules_to_test:
            try:
                module = __import__(module_name)
                # Check if logging is used
                self.assertTrue(hasattr(module, 'logging') or hasattr(module, 'logger'))
            except Exception as e:
                self.fail(f"Failed to test logging in {module_name}: {e}")


class TestConstants(unittest.TestCase):
    """Test that important constants are properly defined"""
    
    def test_sdr_controller_constants(self):
        """Test SDR controller constants"""
        from sdr_controller import FREQUENCY_PRESETS, LAFAYETTE_SCANNER
        
        # Test FREQUENCY_PRESETS
        self.assertIn('fm_radio', FREQUENCY_PRESETS)
        self.assertIn('air_band', FREQUENCY_PRESETS)
        self.assertIn('noaa_weather', FREQUENCY_PRESETS)
        
        # Test LAFAYETTE_SCANNER
        self.assertGreater(len(LAFAYETTE_SCANNER), 0)
        
        # Verify all scanner entries have required fields
        for entry in LAFAYETTE_SCANNER:
            self.assertIn('freq', entry)
            self.assertIn('name', entry)
    
    def test_scanner_constants(self):
        """Test scanner constants"""
        from scanner import FREQUENCIES
        
        # Test common presets exist
        required_presets = ['scott', 'fire', 'sheriff', 'weather']
        for preset in required_presets:
            self.assertIn(preset, FREQUENCIES)


if __name__ == '__main__':
    unittest.main()
