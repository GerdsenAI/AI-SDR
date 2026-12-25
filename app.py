#!/usr/bin/env python3
"""
AI-SDR Web Application - Flask server for SDR control
"""
from flask import Flask, render_template, jsonify, request, send_file, Response
import json
import os
import sys
from datetime import datetime
import threading
import time
import subprocess
import queue
import struct

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sdr_controller import SDRController, FREQUENCY_PRESETS
from ai_processor import AIProcessor
from web_security import (
    advertised_url,
    configure_cors,
    get_api_token,
    install_control_auth,
    parse_server_args,
    resolve_bind_host,
    resolve_bind_port,
    validate_bind_policy,
)

app = Flask(__name__)
configure_cors(app)
install_control_auth(app)

# Initialize SDR controller
sdr = SDRController()
ai = AIProcessor(sdr)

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
    while monitoring_active:
        try:
            strength = sdr.get_signal_strength()
            time.sleep(0.5)
        except:
            pass

@app.route('/')
def index():
    """Main web interface"""
    return render_template('index.html')

@app.route('/api/health')
def health():
    """Liveness probe; reports whether mutating routes require a token."""
    return jsonify({
        'status': 'ok',
        'auth_required': bool(get_api_token()),
    })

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
    success, message = sdr.initialize()
    
    # Start monitoring thread
    global monitoring_active, monitoring_thread
    if success and not monitoring_active:
        monitoring_active = True
        monitoring_thread = threading.Thread(target=monitor_signal)
        monitoring_thread.daemon = True
        monitoring_thread.start()
    
    return jsonify({'success': success, 'message': message})

@app.route('/api/disconnect', methods=['POST'])
def disconnect_sdr():
    """Disconnect SDR device"""
    global monitoring_active
    monitoring_active = False
    sdr.close()
    return jsonify({'success': True, 'message': 'SDR disconnected'})

@app.route('/api/frequency', methods=['POST'])
def set_frequency():
    """Set SDR frequency"""
    data = request.json
    freq_mhz = data.get('frequency', 100)
    success, message = sdr.set_frequency(freq_mhz)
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
    
    results = sdr.scan_frequencies(start, end, step)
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
    
    success, message, action_data = ai.process_command(command)
    return jsonify({
        'success': success,
        'message': message,
        'action': action_data
    })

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
    # Create recordings directory
    os.makedirs('/opt/ai-sdr/recordings', exist_ok=True)
    
    # Try to connect to SDR on startup
    success, message = sdr.initialize()
    if success:
        print(f"SDR connected: {message}")
        monitoring_active = True
        monitoring_thread = threading.Thread(target=monitor_signal)
        monitoring_thread.daemon = True
        monitoring_thread.start()
    else:
        print(f"SDR not connected: {message}")
    
    args = parse_server_args(default_port=5000)
    host = resolve_bind_host(cli_host=args.host)
    port = resolve_bind_port(cli_port=args.port, default=5000)
    token = get_api_token()
    validate_bind_policy(host, token)

    print(f"AI-SDR control UI: {advertised_url(host, port)}")
    if token:
        print("Mutating /api POST routes require Authorization: Bearer <token> or X-API-Token.")
    else:
        print("Listening on loopback; mutating routes are unauthenticated for local clients.")

    app.run(host=host, port=port, debug=False)
