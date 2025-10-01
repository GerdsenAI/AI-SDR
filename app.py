#!/usr/bin/env python3
"""
AI-SDR Web Application - Flask server for SDR control
"""
from flask import Flask, render_template, jsonify, request, send_file, Response
from flask_cors import CORS
import json
import os
import sys
from datetime import datetime
import threading
import time
import subprocess
import queue
import struct
import logging

# Add current directory to path first
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import config and initialize
from config import Config
Config.init_directories()

# Configure logging with Config
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.get_log_file('app')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
logger.info("Configuration loaded and logging initialized")

from sdr_controller import SDRController, FREQUENCY_PRESETS
from ai_processor import AIProcessor
from station_finder import StationFinder

app = Flask(__name__)
CORS(app)
logger.info("Flask application initialized")

# Initialize controllers
sdr = SDRController()
ai_processor = AIProcessor()
station_finder = StationFinder(api_key=Config.OPENAI_API_KEY or Config.ANTHROPIC_API_KEY)

# Background thread for continuous signal monitoring
monitoring_thread = None
monitoring_active = False

# Audio streaming globals
audio_process = None
audio_queue = queue.Queue(maxsize=100)
audio_streaming = False
audio_thread = None

def monitor_signal():
    """Background thread to monitor signal strength"""
    global monitoring_active
    logger.info("Signal monitoring thread started")
    while monitoring_active:
        try:
            strength = sdr.get_signal_strength()
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"Error monitoring signal: {e}")

@app.route('/')
def index():
    """Main web interface"""
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    """Get current SDR status"""
    status = sdr.get_status()
    return jsonify(status)

@app.route('/api/device_info')
def get_device_info():
    """Get SDR device information"""
    info = sdr.get_device_info()
    if info:
        return jsonify(info)
    return jsonify({'error': 'Device not connected'}), 404

@app.route('/api/connect', methods=['POST'])
def connect_sdr():
    """Connect to SDR device"""
    logger.info("Attempting to connect to SDR device")
    success, message = sdr.initialize()
    
    if success:
        logger.info(f"SDR connected successfully: {message}")
    else:
        logger.error(f"SDR connection failed: {message}")
    
    # Start monitoring thread
    global monitoring_active, monitoring_thread
    if success and not monitoring_active:
        monitoring_active = True
        monitoring_thread = threading.Thread(target=monitor_signal)
        monitoring_thread.daemon = True
        monitoring_thread.start()
        logger.info("Signal monitoring started")
    
    return jsonify({'success': success, 'message': message})

@app.route('/api/disconnect', methods=['POST'])
def disconnect_sdr():
    """Disconnect SDR device"""
    logger.info("Disconnecting SDR device")
    global monitoring_active
    monitoring_active = False
    sdr.close()
    logger.info("SDR device disconnected")
    return jsonify({'success': True, 'message': 'SDR disconnected'})

@app.route('/api/frequency', methods=['POST'])
def set_frequency():
    """Set SDR frequency"""
    data = request.json
    freq_mhz = data.get('frequency', 100)
    logger.info(f"Setting frequency to {freq_mhz} MHz")
    success, message = sdr.set_frequency(freq_mhz)
    if success:
        logger.info(f"Frequency set successfully: {message}")
    else:
        logger.error(f"Failed to set frequency: {message}")
    return jsonify({'success': success, 'message': message})

@app.route('/api/gain', methods=['POST'])
def set_gain():
    """Set SDR gain"""
    data = request.json
    gain = data.get('gain', 'auto')
    success, message = sdr.set_gain(gain)
    return jsonify({'success': success, 'message': message})

@app.route('/api/scan', methods=['POST'])
def scan_frequencies():
    """Scan frequency range"""
    data = request.json
    start = data.get('start', 88)
    end = data.get('end', 108)
    step = data.get('step', 0.1)
    
    logger.info(f"Starting frequency scan from {start} to {end} MHz with step {step}")
    results = sdr.scan_frequencies(start, end, step)
    logger.info(f"Scan complete, found {len(results)} frequency points")
    return jsonify({'success': True, 'results': results})

@app.route('/api/record', methods=['POST'])
def start_recording():
    """Start recording"""
    data = request.json
    duration = data.get('duration', 10)
    success, message = sdr.start_recording(duration)
    return jsonify({'success': success, 'message': message})

@app.route('/api/recordings')
def get_recordings():
    """Get list of recordings"""
    return jsonify(sdr.recordings)

@app.route('/api/command', methods=['POST'])
def process_command():
    """Process natural language command"""
    data = request.json
    command = data.get('command', '')
    
    logger.info(f"Processing command: {command}")
    success, message, action_data = ai_processor.process_command(command)
    if success:
        logger.info(f"Command processed successfully: {message}")
    else:
        logger.warning(f"Command processing failed: {message}")
    return jsonify({
        'success': success,
        'message': message,
        'action': action_data
    })

@app.route('/api/find_stations', methods=['POST'])
def find_stations():
    """Find local radio stations by location"""
    data = request.json
    location = data.get('location', '')
    zip_code = data.get('zip', '')
    
    logger.info(f"Finding stations for location: {location or zip_code}")
    
    try:
        if zip_code:
            stations = station_finder.find_by_zip(zip_code)
        elif location:
            stations = station_finder.find_by_location(location)
        else:
            return jsonify({'success': False, 'error': 'Please provide location or ZIP code'})
        
        logger.info(f"Found {len(stations)} stations")
        return jsonify({
            'success': True,
            'stations': stations,
            'count': len(stations)
        })
    except Exception as e:
        logger.error(f"Error finding stations: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/presets')
def get_presets():
    """Get frequency presets"""
    return jsonify(FREQUENCY_PRESETS)

@app.route('/api/signal_strength')
def get_signal_strength():
    """Get current signal strength"""
    strength = sdr.get_signal_strength()
    return jsonify({'strength': strength})

def audio_reader():
    """Read audio from rtl_fm and queue it"""
    global audio_streaming, audio_process
    while audio_streaming and audio_process:
        try:
            chunk = audio_process.stdout.read(4096)
            if chunk:
                try:
                    audio_queue.put(chunk, timeout=0.1)
                except queue.Full:
                    # Queue full, drop oldest
                    try:
                        audio_queue.get_nowait()
                        audio_queue.put(chunk, timeout=0.1)
                    except:
                        pass
            else:
                break
        except:
            break

@app.route('/api/audio/start', methods=['POST'])
def start_audio():
    """Start audio streaming"""
    global audio_process, audio_streaming, audio_thread

    if audio_streaming:
        return jsonify({'success': False, 'message': 'Audio already streaming'})

    try:
        # Get current frequency
        freq_hz = int(sdr.current_frequency)

        # Stop SDR device to free it for rtl_fm
        sdr.close()

        # Start rtl_fm process
        cmd = [
            'rtl_fm',
            '-f', str(freq_hz),
            '-M', 'fm',
            '-s', '24k',
            '-r', '24k',
            '-g', '50',
            '-l', '0'
        ]

        audio_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        audio_streaming = True

        # Start reader thread
        audio_thread = threading.Thread(target=audio_reader)
        audio_thread.daemon = True
        audio_thread.start()

        return jsonify({'success': True, 'message': 'Audio streaming started'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to start audio: {str(e)}'})

@app.route('/api/audio/stop', methods=['POST'])
def stop_audio():
    """Stop audio streaming"""
    global audio_process, audio_streaming

    audio_streaming = False
    if audio_process:
        audio_process.terminate()
        audio_process = None

    # Clear queue
    while not audio_queue.empty():
        try:
            audio_queue.get_nowait()
        except:
            break

    # Reconnect SDR
    sdr.initialize()

    return jsonify({'success': True, 'message': 'Audio streaming stopped'})

def generate_wav_header(sample_rate=24000, bits_per_sample=16, channels=1):
    """Generate WAV file header for streaming"""
    byte_rate = sample_rate * channels * bits_per_sample // 8
    block_align = channels * bits_per_sample // 8

    # WAV header structure (44 bytes)
    header = struct.pack('<4sI4s4sIHHIIHH4sI',
        b'RIFF',           # ChunkID
        0xFFFFFFFF,        # ChunkSize (unknown for streaming)
        b'WAVE',           # Format
        b'fmt ',           # Subchunk1ID
        16,                # Subchunk1Size (16 for PCM)
        1,                 # AudioFormat (1 for PCM)
        channels,          # NumChannels
        sample_rate,       # SampleRate
        byte_rate,         # ByteRate
        block_align,       # BlockAlign
        bits_per_sample,   # BitsPerSample
        b'data',           # Subchunk2ID
        0xFFFFFFFF         # Subchunk2Size (unknown for streaming)
    )
    return header

@app.route('/api/audio/stream')
def audio_stream():
    """Stream audio data to browser with WAV headers"""
    def generate():
        # Send WAV header first
        yield generate_wav_header()

        # Then stream audio chunks
        while True:
            try:
                chunk = audio_queue.get(timeout=1)
                yield chunk
            except queue.Empty:
                # Send silence if no data
                yield b'\x00' * 1024

    return Response(generate(), mimetype='audio/wav')

@app.route('/api/scan_police', methods=['POST'])
def scan_police():
    """Scan for active police/emergency frequencies"""
    active_channels = sdr.scan_police()
    if active_channels:
        # Auto-tune to strongest signal
        strongest = sorted(active_channels, key=lambda x: x['strength'], reverse=True)[0]
        sdr.set_frequency(strongest['frequency'])
        return jsonify({
            'success': True,
            'active_channels': active_channels,
            'tuned_to': strongest,
            'message': f"Found {len(active_channels)} active channels. Tuned to {strongest['name']}"
        })
    else:
        # Default to Scott Police
        sdr.set_frequency(155.025)
        return jsonify({
            'success': True,
            'active_channels': [],
            'message': 'No active channels. Tuned to Scott Police (155.025 MHz)'
        })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting AI-SDR application")
    
    # Try to connect to SDR on startup
    success, message = sdr.initialize()
    if success:
        logger.info(f"SDR connected: {message}")
        print(f"SDR connected: {message}")
        monitoring_active = True
        monitoring_thread = threading.Thread(target=monitor_signal)
        monitoring_thread.daemon = True
        monitoring_thread.start()
    else:
        logger.warning(f"SDR not connected: {message}")
        print(f"SDR not connected: {message}")
    
    # Run Flask app
    logger.info(f"Starting Flask server on {Config.FLASK_HOST}:{Config.FLASK_PORT}")
    app.run(host=Config.FLASK_HOST, port=Config.FLASK_PORT, debug=Config.DEBUG)