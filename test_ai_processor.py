#!/usr/bin/env python3
"""
Unit tests for AI Processor
"""
import unittest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_processor import AIProcessor


class MockSDRController:
    """Mock SDR controller for testing"""
    def __init__(self):
        self.current_frequency = 100.0e6
        self.gain = 'auto'
        self.recordings = []
        
    def set_frequency(self, freq_mhz):
        self.current_frequency = freq_mhz * 1e6
        return True, f"Frequency set to {freq_mhz} MHz"
    
    def set_gain(self, gain_value):
        self.gain = gain_value
        return True, f"Gain set to {gain_value}"
    
    def scan_frequencies(self, start, end, step=0.1):
        return [
            {'frequency': start, 'strength': -50},
            {'frequency': start + step, 'strength': -45},
            {'frequency': end, 'strength': -55}
        ]
    
    def start_recording(self, duration):
        self.recordings.append({'duration': duration})
        return True, f"Recording started for {duration} seconds"
    
    def scan_police(self):
        return [
            {'frequency': 155.025, 'name': 'Scott Police', 'strength': -40}
        ]
    
    def get_status(self):
        return {
            'frequency_mhz': self.current_frequency / 1e6,
            'gain': self.gain,
            'signal_strength': -50,
            'recording': False
        }
    
    def get_signal_strength(self):
        return -50


class TestAIProcessor(unittest.TestCase):
    """Test cases for AI Processor"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_sdr = MockSDRController()
        self.ai = AIProcessor(self.mock_sdr)
    
    def test_tune_frequency_command(self):
        """Test frequency tuning commands"""
        # Test "tune to" pattern
        success, message, action = self.ai.process_command("tune to 100.5 MHz")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'tune')
        self.assertEqual(action['frequency'], 100.5)
        
        # Test "set frequency to" pattern
        success, message, action = self.ai.process_command("set frequency to 88.5")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'tune')
        
        # Test "go to" pattern
        success, message, action = self.ai.process_command("go to 108.0 MHz")
        self.assertTrue(success)
        self.assertEqual(action['frequency'], 108.0)
    
    def test_scan_command(self):
        """Test frequency scanning commands"""
        success, message, action = self.ai.process_command("scan from 88 to 108")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'scan')
        self.assertIn('results', action)
        self.assertGreater(len(action['results']), 0)
    
    def test_gain_command(self):
        """Test gain setting commands"""
        # Test numeric gain
        success, message, action = self.ai.process_command("set gain to 30")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'gain')
        self.assertEqual(action['value'], 30.0)
        
        # Test auto gain
        success, message, action = self.ai.process_command("gain auto")
        self.assertTrue(success)
        self.assertEqual(action['value'], 'auto')
    
    def test_record_command(self):
        """Test recording commands"""
        success, message, action = self.ai.process_command("record for 10 seconds")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'record')
        self.assertEqual(action['duration'], 10)
    
    def test_police_scanner_command(self):
        """Test police scanner commands"""
        success, message, action = self.ai.process_command("police scanner")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'police_scan')
    
    def test_preset_commands(self):
        """Test preset frequency commands"""
        # Test various preset names
        presets = ['fm radio', 'aircraft', 'weather']
        for preset in presets:
            success, message, action = self.ai.process_command(preset)
            self.assertTrue(success)
            self.assertEqual(action['action'], 'preset')
    
    def test_status_command(self):
        """Test status query commands"""
        success, message, action = self.ai.process_command("status")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'status')
        self.assertIn('data', action)
    
    def test_signal_strength_command(self):
        """Test signal strength query"""
        success, message, action = self.ai.process_command("signal strength")
        self.assertTrue(success)
        self.assertEqual(action['action'], 'signal')
        self.assertIn('strength', action)
    
    def test_unknown_command(self):
        """Test handling of unknown commands"""
        success, message, action = self.ai.process_command("do something random")
        self.assertFalse(success)
        self.assertEqual(action['action'], 'help')
        self.assertIn('Unknown command', message)
    
    def test_case_insensitive(self):
        """Test that commands are case insensitive"""
        commands = [
            "TUNE TO 100.5 MHZ",
            "Tune To 100.5 MHz",
            "tune to 100.5 mhz"
        ]
        for cmd in commands:
            success, message, action = self.ai.process_command(cmd)
            self.assertTrue(success)
            self.assertEqual(action['frequency'], 100.5)
    
    def test_analyze_signal(self):
        """Test signal analysis"""
        import numpy as np
        samples = np.array([1+1j, 2+2j, 3+3j])
        analysis = self.ai.analyze_signal(samples)
        
        self.assertIn('mean', analysis)
        self.assertIn('std', analysis)
        self.assertIn('max', analysis)
        self.assertIn('type', analysis)
    
    def test_analyze_signal_empty(self):
        """Test signal analysis with empty array"""
        import numpy as np
        samples = np.array([])
        analysis = self.ai.analyze_signal(samples)
        
        self.assertEqual(analysis, {})


class TestCommandPatterns(unittest.TestCase):
    """Test command pattern building"""
    
    def test_patterns_exist(self):
        """Test that all expected patterns are built"""
        mock_sdr = MockSDRController()
        ai = AIProcessor(mock_sdr)
        
        expected_patterns = [
            'tune_frequency',
            'scan_range',
            'set_gain',
            'record',
            'preset',
            'police_scanner',
            'status',
            'signal'
        ]
        
        for pattern in expected_patterns:
            self.assertIn(pattern, ai.command_patterns)
            self.assertIsInstance(ai.command_patterns[pattern], list)
            self.assertGreater(len(ai.command_patterns[pattern]), 0)


if __name__ == '__main__':
    unittest.main()
