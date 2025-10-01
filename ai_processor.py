#!/usr/bin/env python3
"""
AI Processor Module - Handles natural language command processing
"""
import re
import json
from typing import Dict, Any, Tuple
import logging

# Configure logging
logger = logging.getLogger(__name__)

class AIProcessor:
    def __init__(self, sdr_controller):
        self.sdr = sdr_controller
        self.command_patterns = self._build_patterns()
        logger.info("AIProcessor initialized")
        
    def _build_patterns(self):
        """Build regex patterns for common commands"""
        return {
            'tune_frequency': [
                r'tune to ([\d.]+)\s*(mhz|khz|hz)?',
                r'set frequency to ([\d.]+)\s*(mhz|khz|hz)?',
                r'go to ([\d.]+)\s*(mhz|khz|hz)?',
                r'switch to ([\d.]+)\s*(mhz|khz|hz)?'
            ],
            'scan_range': [
                r'scan from ([\d.]+) to ([\d.]+)',
                r'scan between ([\d.]+) and ([\d.]+)',
                r'search ([\d.]+) to ([\d.]+)'
            ],
            'set_gain': [
                r'set gain to ([\d.]+|auto)',
                r'gain ([\d.]+|auto)'
            ],
            'record': [
                r'record for ([\d]+) seconds?',
                r'start recording for ([\d]+)',
                r'save ([\d]+) seconds?'
            ],
            'preset': [
                r'(fm radio|aircraft|air band|marine|weather|noaa|433|868|915|ads-b|acars|police|lafayette|emergency|fire|sheriff)',
            ],
            'police_scanner': [
                r'police scanner',
                r'scan police',
                r'emergency scanner',
                r'find police',
                r'lafayette police',
                r'scott police'
            ],
            'status': [
                r'status',
                r'what.*frequency',
                r'current settings'
            ],
            'signal': [
                r'signal strength',
                r'how strong',
                r'signal level'
            ]
        }
    
    def process_command(self, command: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Process natural language command and return action"""
        command = command.lower().strip()
        logger.info(f"Processing command: '{command}'")
        
        # Check tune frequency commands
        for pattern in self.command_patterns['tune_frequency']:
            match = re.search(pattern, command)
            if match:
                freq = float(match.group(1))
                unit = match.group(2) if len(match.groups()) > 1 else 'mhz'
                
                # Convert to MHz
                if unit == 'khz':
                    freq = freq / 1000
                elif unit == 'hz':
                    freq = freq / 1e6
                
                success, message = self.sdr.set_frequency(freq)
                return success, message, {'action': 'tune', 'frequency': freq}
        
        # Check scan commands
        for pattern in self.command_patterns['scan_range']:
            match = re.search(pattern, command)
            if match:
                start = float(match.group(1))
                end = float(match.group(2))
                results = self.sdr.scan_frequencies(start, end)
                
                # Find strongest signals
                if results:
                    strongest = sorted(results, key=lambda x: x['strength'], reverse=True)[:5]
                    message = f"Scan complete. Strongest signals: "
                    for sig in strongest:
                        message += f"{sig['frequency']:.1f}MHz ({sig['strength']:.1f}dBm), "
                    return True, message.rstrip(', '), {'action': 'scan', 'results': results}
                return False, "Scan failed", {}
        
        # Check gain commands
        for pattern in self.command_patterns['set_gain']:
            match = re.search(pattern, command)
            if match:
                gain = match.group(1)
                if gain != 'auto':
                    gain = float(gain)
                success, message = self.sdr.set_gain(gain)
                return success, message, {'action': 'gain', 'value': gain}
        
        # Check record commands
        for pattern in self.command_patterns['record']:
            match = re.search(pattern, command)
            if match:
                duration = int(match.group(1))
                success, message = self.sdr.start_recording(duration)
                return success, message, {'action': 'record', 'duration': duration}
        
        # Check police scanner commands
        for pattern in self.command_patterns['police_scanner']:
            if re.search(pattern, command):
                active = self.sdr.scan_police()
                if active:
                    # Tune to strongest active channel
                    strongest = sorted(active, key=lambda x: x['strength'], reverse=True)[0]
                    self.sdr.set_frequency(strongest['frequency'])
                    message = f"Found {len(active)} active channels. Tuned to {strongest['name']} ({strongest['frequency']} MHz, {strongest['strength']:.1f} dBm)"
                    return True, message, {'action': 'police_scan', 'active': active}
                else:
                    # Default to Scott Police
                    self.sdr.set_frequency(155.025)
                    return True, "No active channels found. Tuned to Scott Police (155.025 MHz)", {'action': 'police_scan'}
        
        # Check preset commands
        for pattern in self.command_patterns['preset']:
            match = re.search(pattern, command)
            if match:
                preset_name = match.group(1).replace(' ', '_')
                
                # Map common names
                preset_map = {
                    'aircraft': 'air_band',
                    'air_band': 'air_band',
                    'fm_radio': 'fm_radio',
                    'marine': 'marine_vhf',
                    'weather': 'noaa_weather',
                    'noaa': 'noaa_weather',
                    '433': 'ism_433',
                    '868': 'ism_868', 
                    '915': 'ism_915',
                    'ads-b': 'ads_b',
                    'acars': 'acars',
                    'police': 'lafayette_police',
                    'lafayette': 'lafayette_police',
                    'emergency': 'emergency_ops',
                    'fire': 'lafayette_fire',
                    'sheriff': 'lafayette_sheriff'
                }
                
                from sdr_controller import FREQUENCY_PRESETS
                
                if preset_name in preset_map:
                    preset_key = preset_map[preset_name]
                    if preset_key in FREQUENCY_PRESETS:
                        preset = FREQUENCY_PRESETS[preset_key]
                        if 'freq' in preset:
                            success, message = self.sdr.set_frequency(preset['freq'])
                        else:
                            # Tune to middle of range
                            freq = (preset['start'] + preset['end']) / 2
                            success, message = self.sdr.set_frequency(freq)
                        return success, f"Tuned to {preset['name']}", {'action': 'preset', 'preset': preset_key}
        
        # Check status commands
        for pattern in self.command_patterns['status']:
            if re.search(pattern, command):
                status = self.sdr.get_status()
                message = f"Frequency: {status['frequency_mhz']:.3f} MHz, "
                message += f"Gain: {status['gain']}, "
                message += f"Signal: {status['signal_strength']:.1f} dBm"
                if status['recording']:
                    message += ", Recording in progress"
                return True, message, {'action': 'status', 'data': status}
        
        # Check signal strength commands
        for pattern in self.command_patterns['signal']:
            if re.search(pattern, command):
                strength = self.sdr.get_signal_strength()
                return True, f"Signal strength: {strength:.1f} dBm", {'action': 'signal', 'strength': strength}
        
        # Unknown command - provide help
        return False, self._get_help_message(), {'action': 'help'}
    
    def _get_help_message(self):
        """Return help message with example commands"""
        return """Unknown command. Try:
• "Tune to 100.5 MHz" - Set frequency
• "Scan from 88 to 108" - Scan range
• "Set gain to 30" or "gain auto"
• "Record for 10 seconds"
• "FM radio" or "Aircraft" - Presets
• "Status" - Current settings
• "Signal strength" - Get signal level"""
    
    def analyze_signal(self, samples):
        """Analyze signal characteristics (placeholder for future ML)"""
        # This is where we could add signal classification
        # For now, just return basic stats
        import numpy as np
        
        if len(samples) == 0:
            return {}
        
        return {
            'mean': float(np.mean(np.abs(samples))),
            'std': float(np.std(np.abs(samples))),
            'max': float(np.max(np.abs(samples))),
            'type': 'unknown'  # Future: Use ML to classify
        }