#!/usr/bin/env python3
"""
SDR Interface - Hardware abstraction layer for multiple SDR devices
Supports RTL-SDR, HackRF, LimeSDR, and other SoapySDR-compatible devices
"""
import numpy as np
from typing import Optional, List, Dict, Tuple, Callable
import threading
import queue
import logging

# Try to import SDR libraries
try:
    from rtlsdr import RtlSdr
    RTLSDR_AVAILABLE = True
except ImportError:
    RTLSDR_AVAILABLE = False
    logging.warning("pyrtlsdr not available - RTL-SDR support disabled")

try:
    import SoapySDR
    from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32
    SOAPYSDR_AVAILABLE = True
except ImportError:
    SOAPYSDR_AVAILABLE = False
    logging.warning("SoapySDR not available - multi-device support limited")


class SDRDevice:
    """Abstract base class for SDR devices"""

    def __init__(self):
        self.device = None
        self.sample_rate = 2.048e6
        self.center_freq = 100e6
        self.gain = 'auto'
        self.is_streaming = False
        self.stream_callback: Optional[Callable] = None
        self._stream_thread: Optional[threading.Thread] = None
        self._sample_queue: queue.Queue = queue.Queue(maxsize=100)

    def open(self) -> bool:
        """Open device connection"""
        raise NotImplementedError

    def close(self) -> None:
        """Close device connection"""
        raise NotImplementedError

    def set_sample_rate(self, rate: float) -> None:
        """Set sample rate in Hz"""
        raise NotImplementedError

    def set_center_frequency(self, freq: float) -> None:
        """Set center frequency in Hz"""
        raise NotImplementedError

    def set_gain(self, gain: float) -> None:
        """Set gain (dB or 'auto')"""
        raise NotImplementedError

    def read_samples(self, num_samples: int) -> np.ndarray:
        """Read IQ samples"""
        raise NotImplementedError

    def get_device_info(self) -> Dict:
        """Get device information"""
        raise NotImplementedError


class RTLSDRDevice(SDRDevice):
    """RTL-SDR device implementation (NooElec NESDR Nano 3 compatible)"""

    def __init__(self, device_index: int = 0):
        super().__init__()
        self.device_index = device_index
        self.device: Optional[RtlSdr] = None

        # NooElec NESDR Nano 3 specifications
        self.min_freq = 25e6  # 25 MHz
        self.max_freq = 1750e6  # 1750 MHz
        self.tuner_type = "R820T2"

    def open(self) -> bool:
        """Open RTL-SDR device"""
        if not RTLSDR_AVAILABLE:
            logging.error("pyrtlsdr not installed")
            return False

        try:
            self.device = RtlSdr(device_index=self.device_index)
            self.device.sample_rate = self.sample_rate
            self.device.center_freq = self.center_freq
            if self.gain != 'auto':
                self.device.gain = self.gain
            else:
                self.device.gain = 'auto'

            logging.info(f"RTL-SDR opened: {self.get_device_info()}")
            return True

        except Exception as e:
            logging.error(f"Failed to open RTL-SDR: {e}")
            return False

    def close(self) -> None:
        """Close RTL-SDR device"""
        self.stop_stream()
        if self.device:
            try:
                self.device.close()
            except:
                pass
            self.device = None

    def set_sample_rate(self, rate: float) -> Tuple[bool, str]:
        """
        Set sample rate with validation

        Returns:
            (success, message) tuple
        """
        try:
            # Validate sample rate
            if rate <= 0:
                return False, "Sample rate must be positive"

            if rate > 3.2e6:  # RTL-SDR max
                logging.warning(f"Sample rate {rate/1e6:.1f} MHz may be too high for RTL-SDR")

            self.sample_rate = rate
            if self.device:
                self.device.sample_rate = rate
                logging.info(f"Sample rate set to {rate/1e6:.3f} MHz")

            return True, f"Sample rate set to {rate/1e6:.3f} MHz"

        except Exception as e:
            error_msg = f"Failed to set sample rate: {str(e)}"
            logging.error(error_msg)
            return False, error_msg

    def set_center_frequency(self, freq: float) -> Tuple[bool, str]:
        """
        Set center frequency with validation

        Returns:
            (success, message) tuple
        """
        try:
            # Validate frequency
            if freq <= 0:
                return False, "Frequency must be positive"

            # Clamp to valid range
            original_freq = freq
            freq = max(self.min_freq, min(self.max_freq, freq))

            if freq != original_freq:
                logging.warning(f"Frequency {original_freq/1e6:.1f} MHz clamped to valid range")

            self.center_freq = freq
            if self.device:
                self.device.center_freq = freq
                logging.info(f"Tuned to {freq/1e6:.3f} MHz")

            return True, f"Tuned to {freq/1e6:.3f} MHz"

        except Exception as e:
            error_msg = f"Failed to set frequency: {str(e)}"
            logging.error(error_msg)
            return False, error_msg

    def set_gain(self, gain) -> Tuple[bool, str]:
        """
        Set gain with validation

        Returns:
            (success, message) tuple
        """
        try:
            if gain != 'auto':
                # Validate numeric gain
                try:
                    gain_value = float(gain)
                    if gain_value < 0 or gain_value > 50:
                        logging.warning(f"Gain {gain_value} dB may be out of optimal range (0-50 dB)")
                except (ValueError, TypeError):
                    return False, f"Invalid gain value: {gain}"

            self.gain = gain
            if self.device:
                self.device.gain = gain
                logging.info(f"Gain set to {gain}")

            return True, f"Gain set to {gain}"

        except Exception as e:
            error_msg = f"Failed to set gain: {str(e)}"
            logging.error(error_msg)
            return False, error_msg

    def read_samples(self, num_samples: int) -> np.ndarray:
        """Read IQ samples synchronously"""
        if not self.device:
            return np.array([], dtype=np.complex64)

        try:
            samples = self.device.read_samples(num_samples)
            return samples
        except Exception as e:
            logging.error(f"Error reading samples: {e}")
            return np.array([], dtype=np.complex64)

    def start_stream(self, callback: Optional[Callable] = None) -> None:
        """
        Start continuous streaming

        Args:
            callback: Function to call with samples: callback(samples: np.ndarray)
        """
        if self.is_streaming:
            return

        self.stream_callback = callback
        self.is_streaming = True
        self._stream_thread = threading.Thread(target=self._stream_worker, daemon=True)
        self._stream_thread.start()

    def stop_stream(self) -> None:
        """Stop streaming"""
        self.is_streaming = False
        if self._stream_thread:
            self._stream_thread.join(timeout=1.0)
            self._stream_thread = None

    def _stream_worker(self) -> None:
        """Stream worker thread"""
        samples_per_read = 1024 * 16  # 16K samples per read

        while self.is_streaming and self.device:
            try:
                samples = self.device.read_samples(samples_per_read)

                # Put in queue
                try:
                    self._sample_queue.put_nowait(samples)
                except queue.Full:
                    # Drop oldest if queue full
                    try:
                        self._sample_queue.get_nowait()
                        self._sample_queue.put_nowait(samples)
                    except:
                        pass

                # Call callback if provided
                if self.stream_callback:
                    try:
                        self.stream_callback(samples)
                    except Exception as e:
                        logging.error(f"Stream callback error: {e}")

            except Exception as e:
                logging.error(f"Stream worker error: {e}")
                break

    def get_samples_from_queue(self, timeout: float = 0.1) -> Optional[np.ndarray]:
        """Get samples from queue (non-blocking)"""
        try:
            return self._sample_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def get_device_info(self) -> Dict:
        """Get device information"""
        info = {
            'type': 'RTL-SDR',
            'tuner': self.tuner_type,
            'frequency_range': f"{self.min_freq/1e6:.0f} - {self.max_freq/1e6:.0f} MHz",
            'sample_rate': self.sample_rate,
            'center_frequency': self.center_freq,
            'gain': self.gain
        }

        if self.device:
            info['valid_gains'] = self.device.valid_gains_db
            info['center_freq_mhz'] = self.device.center_freq / 1e6

        return info

    def get_valid_gains(self) -> List[float]:
        """Get list of valid gain values"""
        if self.device:
            return self.device.valid_gains_db
        return [0.0, 9.0, 14.4, 27.0, 37.2, 77.6, 87.0, 125.0, 144.0, 157.0,
                166.0, 197.0, 207.0, 229.0, 254.0, 280.0, 297.0, 328.0,
                338.0, 364.0, 372.0, 386.0, 402.0, 421.0, 434.0, 439.0,
                445.0, 480.0, 496.0]


class SoapySDRDevice(SDRDevice):
    """SoapySDR device implementation (supports multiple hardware types)"""

    def __init__(self, device_args: Optional[Dict] = None):
        super().__init__()
        self.device_args = device_args or {}
        self.device: Optional[SoapySDR.Device] = None
        self.rx_stream = None

    def open(self) -> bool:
        """Open SoapySDR device"""
        if not SOAPYSDR_AVAILABLE:
            logging.error("SoapySDR not installed")
            return False

        try:
            # Convert args dict to string
            args_str = ",".join([f"{k}={v}" for k, v in self.device_args.items()])
            self.device = SoapySDR.Device(args_str)

            # Setup RX stream
            self.rx_stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)

            # Set initial parameters
            self.device.setSampleRate(SOAPY_SDR_RX, 0, self.sample_rate)
            self.device.setFrequency(SOAPY_SDR_RX, 0, self.center_freq)

            if self.gain != 'auto':
                self.device.setGain(SOAPY_SDR_RX, 0, self.gain)

            logging.info(f"SoapySDR opened: {self.get_device_info()}")
            return True

        except Exception as e:
            logging.error(f"Failed to open SoapySDR device: {e}")
            return False

    def close(self) -> None:
        """Close SoapySDR device"""
        if self.rx_stream and self.device:
            try:
                self.device.deactivateStream(self.rx_stream)
                self.device.closeStream(self.rx_stream)
            except:
                pass

        if self.device:
            self.device = None

    def set_sample_rate(self, rate: float) -> None:
        """Set sample rate"""
        self.sample_rate = rate
        if self.device:
            self.device.setSampleRate(SOAPY_SDR_RX, 0, rate)

    def set_center_frequency(self, freq: float) -> None:
        """Set center frequency"""
        self.center_freq = freq
        if self.device:
            self.device.setFrequency(SOAPY_SDR_RX, 0, freq)

    def set_gain(self, gain: float) -> None:
        """Set gain"""
        self.gain = gain
        if self.device and gain != 'auto':
            self.device.setGain(SOAPY_SDR_RX, 0, gain)

    def read_samples(self, num_samples: int) -> np.ndarray:
        """Read IQ samples"""
        if not self.device or not self.rx_stream:
            return np.array([], dtype=np.complex64)

        try:
            buff = np.array([0]*num_samples, dtype=np.complex64)
            sr = self.device.readStream(self.rx_stream, [buff], num_samples)
            return buff[:sr.ret]
        except Exception as e:
            logging.error(f"Error reading samples: {e}")
            return np.array([], dtype=np.complex64)

    def get_device_info(self) -> Dict:
        """Get device information"""
        info = {
            'type': 'SoapySDR',
            'sample_rate': self.sample_rate,
            'center_frequency': self.center_freq,
            'gain': self.gain
        }

        if self.device:
            info['driver'] = self.device.getDriverKey()
            info['hardware'] = self.device.getHardwareKey()

        return info


class SDRController:
    """
    High-level SDR controller
    Auto-detects and manages SDR devices
    """

    def __init__(self):
        self.device: Optional[SDRDevice] = None
        self.device_type: str = "none"

    def detect_devices(self) -> List[Dict]:
        """Detect available SDR devices"""
        devices = []

        # Try RTL-SDR
        if RTLSDR_AVAILABLE:
            try:
                from rtlsdr import librtlsdr
                device_count = librtlsdr.rtlsdr_get_device_count()
                for i in range(device_count):
                    devices.append({
                        'type': 'rtlsdr',
                        'index': i,
                        'name': f'RTL-SDR #{i}',
                        'description': 'RTL2832U-based SDR'
                    })
            except:
                pass

        # Try SoapySDR
        if SOAPYSDR_AVAILABLE:
            try:
                results = SoapySDR.Device.enumerate()
                for i, result in enumerate(results):
                    devices.append({
                        'type': 'soapysdr',
                        'index': i,
                        'name': result.get('label', f'SoapySDR #{i}'),
                        'description': result.get('driver', 'Unknown'),
                        'args': result
                    })
            except:
                pass

        return devices

    def open_device(self, device_type: str = 'auto', device_index: int = 0) -> bool:
        """
        Open SDR device

        Args:
            device_type: 'auto', 'rtlsdr', or 'soapysdr'
            device_index: Device index

        Returns:
            True if successful
        """
        # Close existing device
        if self.device:
            self.device.close()
            self.device = None

        # Auto-detect
        if device_type == 'auto':
            if RTLSDR_AVAILABLE:
                device_type = 'rtlsdr'
            elif SOAPYSDR_AVAILABLE:
                device_type = 'soapysdr'
            else:
                logging.error("No SDR libraries available")
                return False

        # Open device
        if device_type == 'rtlsdr':
            self.device = RTLSDRDevice(device_index)
            success = self.device.open()
            if success:
                self.device_type = 'rtlsdr'
            return success

        elif device_type == 'soapysdr':
            self.device = SoapySDRDevice()
            success = self.device.open()
            if success:
                self.device_type = 'soapysdr'
            return success

        return False

    def close_device(self) -> None:
        """Close current device"""
        if self.device:
            self.device.close()
            self.device = None
            self.device_type = "none"

    def is_open(self) -> bool:
        """Check if device is open"""
        return self.device is not None

    def get_device_info(self) -> Dict:
        """Get current device info"""
        if self.device:
            return self.device.get_device_info()
        return {'type': 'none'}

    # Proxy methods to current device with error handling
    def set_sample_rate(self, rate: float) -> Tuple[bool, str]:
        """Set sample rate with validation"""
        if self.device:
            return self.device.set_sample_rate(rate)
        return False, "No device connected"

    def set_center_frequency(self, freq: float) -> Tuple[bool, str]:
        """Set center frequency with validation"""
        if self.device:
            return self.device.set_center_frequency(freq)
        return False, "No device connected"

    def set_gain(self, gain) -> Tuple[bool, str]:
        """Set gain with validation"""
        if self.device:
            return self.device.set_gain(gain)
        return False, "No device connected"

    def read_samples(self, num_samples: int) -> np.ndarray:
        if self.device:
            return self.device.read_samples(num_samples)
        return np.array([], dtype=np.complex64)

    def start_stream(self, callback: Optional[Callable] = None) -> None:
        if self.device and hasattr(self.device, 'start_stream'):
            self.device.start_stream(callback)

    def stop_stream(self) -> None:
        if self.device and hasattr(self.device, 'stop_stream'):
            self.device.stop_stream()

    def get_samples_from_queue(self, timeout: float = 0.1) -> Optional[np.ndarray]:
        if self.device and hasattr(self.device, 'get_samples_from_queue'):
            return self.device.get_samples_from_queue(timeout)
        return None
