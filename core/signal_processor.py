#!/usr/bin/env python3
"""
Signal Processor - FFT, Demodulation, and DSP operations
"""
import numpy as np
from scipy import signal
from scipy.fft import fft, fftfreq, fftshift
from typing import Tuple, Optional
from collections import deque
import logging


class SignalProcessor:
    """Handles signal processing operations"""

    def __init__(self, sample_rate: float = 2.048e6):
        """
        Initialize signal processor

        Args:
            sample_rate: Sample rate in Hz
        """
        self.sample_rate = sample_rate
        self.fft_size = 2048
        self.window_type = 'hann'
        self.averaging_count = 3

        # For averaging
        self.fft_history = deque(maxlen=self.averaging_count)

        # Waterfall history
        self.waterfall_history = deque(maxlen=500)

    def compute_fft(self, samples: np.ndarray,
                    fft_size: Optional[int] = None,
                    window: Optional[str] = None,
                    average: bool = True) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute FFT of IQ samples

        Args:
            samples: Complex IQ samples
            fft_size: FFT size (uses default if None)
            window: Window function ('hann', 'hamming', 'blackman', 'bartlett')
            average: Whether to average with previous FFTs

        Returns:
            (frequencies, power_db) tuple
        """
        if len(samples) == 0:
            return np.array([]), np.array([])

        fft_size = fft_size or self.fft_size
        window_type = window or self.window_type

        # Truncate or pad samples to FFT size
        if len(samples) > fft_size:
            samples = samples[:fft_size]
        elif len(samples) < fft_size:
            samples = np.pad(samples, (0, fft_size - len(samples)))

        # Apply window function
        window_func = self._get_window(window_type, fft_size)
        windowed = samples * window_func

        # Compute FFT
        spectrum = fft(windowed)
        spectrum = fftshift(spectrum)

        # Compute power spectrum in dB
        power = np.abs(spectrum) ** 2
        power_db = 10 * np.log10(power + 1e-10)  # Avoid log(0)

        # Averaging
        if average:
            self.fft_history.append(power_db)
            if len(self.fft_history) > 1:
                power_db = np.mean(list(self.fft_history), axis=0)

        # Frequency axis
        freqs = fftshift(fftfreq(fft_size, 1/self.sample_rate))

        # Add to waterfall history
        self.waterfall_history.append(power_db)

        return freqs, power_db

    def get_waterfall_data(self) -> np.ndarray:
        """
        Get waterfall data as 2D array

        Returns:
            2D array (time x frequency) of power values
        """
        if len(self.waterfall_history) == 0:
            return np.array([[]])

        return np.array(list(self.waterfall_history))

    def _get_window(self, window_type: str, size: int) -> np.ndarray:
        """Get window function"""
        if window_type == 'hann':
            return np.hanning(size)
        elif window_type == 'hamming':
            return np.hamming(size)
        elif window_type == 'blackman':
            return np.blackman(size)
        elif window_type == 'bartlett':
            return np.bartlett(size)
        else:
            return np.ones(size)  # Rectangular

    def demodulate_am(self, samples: np.ndarray) -> np.ndarray:
        """
        Demodulate AM signal

        Args:
            samples: Complex IQ samples

        Returns:
            Demodulated audio samples
        """
        # AM demodulation: take magnitude
        audio = np.abs(samples)

        # Remove DC component
        audio = audio - np.mean(audio)

        # Normalize
        if np.max(np.abs(audio)) > 0:
            audio = audio / np.max(np.abs(audio))

        return audio

    def demodulate_fm(self, samples: np.ndarray, wide: bool = True) -> np.ndarray:
        """
        Demodulate FM signal

        Args:
            samples: Complex IQ samples
            wide: True for WFM (broadcast), False for NFM (narrowband)

        Returns:
            Demodulated audio samples
        """
        # FM demodulation using phase differentiation
        # y[n] = angle(x[n] * conj(x[n-1]))

        # Calculate instantaneous phase
        phase = np.angle(samples[1:] * np.conj(samples[:-1]))

        # Unwrap phase (optional, helps with discontinuities)
        phase = np.unwrap(phase)

        # For WFM, apply de-emphasis filter
        if wide:
            # De-emphasis: 75 µs in North America, 50 µs in Europe
            # Simple lowpass filter approximation
            b, a = signal.butter(1, 15000, btype='low', fs=self.sample_rate)
            phase = signal.filtfilt(b, a, phase)

        # Normalize
        if np.max(np.abs(phase)) > 0:
            phase = phase / np.max(np.abs(phase))

        return phase

    def demodulate_ssb(self, samples: np.ndarray, mode: str = 'usb') -> np.ndarray:
        """
        Demodulate SSB (Single Sideband) signal

        Args:
            samples: Complex IQ samples
            mode: 'usb' (upper sideband) or 'lsb' (lower sideband)

        Returns:
            Demodulated audio samples
        """
        # SSB demodulation: extract real part after frequency shift
        if mode == 'usb':
            # Upper sideband: take real part
            audio = np.real(samples)
        else:  # lsb
            # Lower sideband: take imaginary part
            audio = np.imag(samples)

        # Apply bandpass filter (typical voice bandwidth: 300-3000 Hz)
        nyquist = self.sample_rate / 2
        low = 300 / nyquist
        high = 3000 / nyquist
        b, a = signal.butter(4, [low, high], btype='band')
        audio = signal.filtfilt(b, a, audio)

        # Normalize
        if np.max(np.abs(audio)) > 0:
            audio = audio / np.max(np.abs(audio))

        return audio

    def demodulate_cw(self, samples: np.ndarray, tone_freq: float = 800) -> np.ndarray:
        """
        Demodulate CW (Morse code) signal

        Args:
            samples: Complex IQ samples
            tone_freq: Audio tone frequency in Hz (typically 600-800 Hz)

        Returns:
            Demodulated audio with tone
        """
        # CW demodulation: Beat Frequency Oscillator (BFO)
        # Mix with local oscillator to produce audio tone

        # Generate BFO tone
        t = np.arange(len(samples)) / self.sample_rate
        bfo = np.exp(2j * np.pi * tone_freq * t)

        # Mix
        mixed = samples * bfo

        # Take real part
        audio = np.real(mixed)

        # Lowpass filter (CW bandwidth ~500 Hz)
        b, a = signal.butter(3, 500, btype='low', fs=self.sample_rate)
        audio = signal.filtfilt(b, a, audio)

        # Normalize
        if np.max(np.abs(audio)) > 0:
            audio = audio / np.max(np.abs(audio))

        return audio

    def resample_audio(self, audio: np.ndarray, target_rate: int = 48000) -> np.ndarray:
        """
        Resample audio to target sample rate

        Args:
            audio: Input audio samples
            target_rate: Target sample rate (typically 48000 or 44100)

        Returns:
            Resampled audio
        """
        if self.sample_rate == target_rate:
            return audio

        # Calculate resampling ratio
        num_samples = int(len(audio) * target_rate / self.sample_rate)

        # Resample using scipy
        resampled = signal.resample(audio, num_samples)

        return resampled

    def apply_bandpass_filter(self, samples: np.ndarray,
                              low_freq: float,
                              high_freq: float,
                              order: int = 5) -> np.ndarray:
        """
        Apply bandpass filter

        Args:
            samples: Input samples
            low_freq: Low cutoff frequency (Hz)
            high_freq: High cutoff frequency (Hz)
            order: Filter order

        Returns:
            Filtered samples
        """
        nyquist = self.sample_rate / 2
        low = low_freq / nyquist
        high = high_freq / nyquist

        # Clamp to valid range
        low = max(0.001, min(0.999, low))
        high = max(0.001, min(0.999, high))

        if low >= high:
            return samples

        b, a = signal.butter(order, [low, high], btype='band')
        filtered = signal.filtfilt(b, a, samples)

        return filtered

    def apply_lowpass_filter(self, samples: np.ndarray,
                             cutoff_freq: float,
                             order: int = 5) -> np.ndarray:
        """Apply lowpass filter"""
        nyquist = self.sample_rate / 2
        cutoff = cutoff_freq / nyquist
        cutoff = max(0.001, min(0.999, cutoff))

        b, a = signal.butter(order, cutoff, btype='low')
        filtered = signal.filtfilt(b, a, samples)

        return filtered

    def apply_highpass_filter(self, samples: np.ndarray,
                              cutoff_freq: float,
                              order: int = 5) -> np.ndarray:
        """Apply highpass filter"""
        nyquist = self.sample_rate / 2
        cutoff = cutoff_freq / nyquist
        cutoff = max(0.001, min(0.999, cutoff))

        b, a = signal.butter(order, cutoff, btype='high')
        filtered = signal.filtfilt(b, a, samples)

        return filtered

    def measure_signal_strength(self, samples: np.ndarray) -> float:
        """
        Measure signal strength (RSSI)

        Args:
            samples: IQ samples

        Returns:
            Signal strength in dBm
        """
        if len(samples) == 0:
            return -100.0

        # Calculate power
        power = np.mean(np.abs(samples) ** 2)

        # Convert to dBm (reference: 1mW into 50 ohms)
        if power > 0:
            power_dbm = 10 * np.log10(power) - 30
        else:
            power_dbm = -100.0

        return power_dbm

    def estimate_snr(self, samples: np.ndarray,
                     signal_bw_hz: float = 10000) -> float:
        """
        Estimate Signal-to-Noise Ratio

        Args:
            samples: IQ samples
            signal_bw_hz: Estimated signal bandwidth

        Returns:
            SNR in dB
        """
        # Compute FFT
        freqs, power_db = self.compute_fft(samples, average=False)

        # Find peak (signal)
        peak_idx = np.argmax(power_db)
        signal_power = power_db[peak_idx]

        # Estimate noise floor (average of bins outside signal BW)
        # This is a simplified approach
        bw_bins = int((signal_bw_hz / self.sample_rate) * len(power_db))
        start_idx = max(0, peak_idx - bw_bins // 2)
        end_idx = min(len(power_db), peak_idx + bw_bins // 2)

        # Noise is average of bins outside signal
        noise_bins = np.concatenate([power_db[:start_idx], power_db[end_idx:]])
        if len(noise_bins) > 0:
            noise_floor = np.mean(noise_bins)
        else:
            noise_floor = signal_power - 20  # Fallback

        snr = signal_power - noise_floor
        return snr

    def detect_peaks(self, samples: np.ndarray,
                     threshold_db: float = 10,
                     min_spacing_hz: float = 10000) -> list:
        """
        Detect signal peaks in spectrum

        Args:
            samples: IQ samples
            threshold_db: Threshold above noise floor (dB)
            min_spacing_hz: Minimum spacing between peaks

        Returns:
            List of (frequency, power) tuples
        """
        freqs, power_db = self.compute_fft(samples, average=True)

        # Estimate noise floor
        noise_floor = np.percentile(power_db, 25)

        # Find peaks above threshold
        peak_indices, properties = signal.find_peaks(
            power_db,
            height=noise_floor + threshold_db,
            distance=int((min_spacing_hz / self.sample_rate) * len(power_db))
        )

        # Convert to frequency/power pairs
        peaks = []
        for idx in peak_indices:
            freq = freqs[idx]
            power = power_db[idx]
            peaks.append((freq, power))

        return peaks

    def clear_history(self) -> None:
        """Clear FFT and waterfall history"""
        self.fft_history.clear()
        self.waterfall_history.clear()
