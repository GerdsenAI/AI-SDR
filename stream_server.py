#!/usr/bin/env python3
"""
RTL-SDR Audio Streaming Server
Streams audio over HTTP for browser playback
"""
from flask import Flask, Response, render_template_string
import subprocess
import threading
import queue
import time
import signal
import sys
import logging
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/opt/ai-sdr/logs/stream_server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
audio_queue = queue.Queue(maxsize=100)
rtl_process = None
streaming = False

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Lafayette Police Scanner</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            margin: 0;
        }
        .container {
            text-align: center;
            background: rgba(0,0,0,0.3);
            padding: 40px;
            border-radius: 20px;
        }
        h1 { margin-bottom: 30px; }
        .freq-display {
            font-size: 3em;
            font-weight: bold;
            margin: 20px 0;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
        }
        .controls {
            margin: 30px 0;
        }
        button {
            background: rgba(255,255,255,0.2);
            border: 2px solid white;
            color: white;
            padding: 15px 30px;
            font-size: 18px;
            border-radius: 10px;
            cursor: pointer;
            margin: 10px;
        }
        button:hover {
            background: rgba(255,255,255,0.3);
        }
        audio {
            width: 100%;
            margin-top: 20px;
        }
        .status {
            margin-top: 20px;
            padding: 10px;
            background: rgba(0,255,0,0.2);
            border-radius: 5px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚔 Lafayette Police Scanner</h1>
        <div class="freq-display">{{ frequency }} MHz</div>
        <div>{{ station_name }}</div>
        
        <div class="controls">
            <audio controls autoplay>
                <source src="/audio_stream" type="audio/wav">
                Your browser does not support audio streaming.
            </audio>
        </div>
        
        <div class="status">
            🔴 LIVE - Streaming Audio
        </div>
        
        <div style="margin-top: 30px;">
            <button onclick="location.href='/station/scott'">Scott Police</button>
            <button onclick="location.href='/station/fire'">Fire Dept</button>
            <button onclick="location.href='/station/sheriff'">Sheriff</button>
            <button onclick="location.href='/station/weather'">Weather</button>
        </div>
    </div>
</body>
</html>
"""

STATIONS = {
    'scott': {'freq': 155.025, 'name': 'Scott Police Dispatch'},
    'fire': {'freq': 154.220, 'name': 'Fire Department'},
    'sheriff': {'freq': 854.9625, 'name': 'Parish Sheriff'},
    'weather': {'freq': 162.475, 'name': 'NOAA Weather'}
}

current_station = 'scott'

def rtl_fm_stream(frequency):
    """Stream RTL-FM audio data"""
    global rtl_process, streaming
    
    freq_hz = int(frequency * 1000000)
    logger.info(f"Starting audio stream for {frequency} MHz")
    
    # Stop any existing stream
    if rtl_process:
        logger.info("Stopping existing stream")
        rtl_process.terminate()
        time.sleep(1)
    
    # Stop AI-SDR service
    logger.info("Stopping AI-SDR service")
    subprocess.run(['sudo', 'systemctl', 'stop', 'ai-sdr.service'], 
                   capture_output=True)
    
    cmd = [
        'rtl_fm',
        '-f', str(freq_hz),
        '-M', 'fm',
        '-s', '24k',
        '-r', '24k',
        '-g', '50',
        '-l', '0'
    ]
    
    rtl_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    streaming = True
    
    # Read and queue audio data
    while streaming:
        chunk = rtl_process.stdout.read(4096)
        if chunk:
            try:
                audio_queue.put(chunk, timeout=0.1)
            except:
                # Queue full, drop oldest
                try:
                    audio_queue.get_nowait()
                    audio_queue.put(chunk, timeout=0.1)
                except:
                    pass
        else:
            break

@app.route('/')
def index():
    station = STATIONS[current_station]
    return render_template_string(HTML_TEMPLATE, 
                                 frequency=station['freq'],
                                 station_name=station['name'])

@app.route('/station/<name>')
def change_station(name):
    global current_station
    if name in STATIONS:
        current_station = name
        # Restart stream with new frequency
        threading.Thread(target=rtl_fm_stream, 
                        args=(STATIONS[name]['freq'],),
                        daemon=True).start()
    return index()

@app.route('/audio_stream')
def audio_stream():
    """Stream audio data to browser"""
    def generate():
        while True:
            try:
                chunk = audio_queue.get(timeout=1)
                yield chunk
            except:
                # Send silence if no data
                yield b'\x00' * 1024
    
    return Response(generate(), mimetype='audio/wav')

def signal_handler(sig, frame):
    global streaming, rtl_process
    streaming = False
    if rtl_process:
        rtl_process.terminate()
    subprocess.run(['sudo', 'systemctl', 'start', 'ai-sdr.service'], 
                   capture_output=True)
    sys.exit(0)

if __name__ == '__main__':
    signal.signal(signal.SIGINT, signal_handler)
    
    # Create logs directory
    os.makedirs('/opt/ai-sdr/logs', exist_ok=True)
    
    logger.info("Starting Police Scanner Web Audio Streamer")
    
    # Start initial stream
    threading.Thread(target=rtl_fm_stream, 
                    args=(STATIONS[current_station]['freq'],),
                    daemon=True).start()
    
    print("=" * 50)
    print("POLICE SCANNER WEB AUDIO STREAMER")
    print("=" * 50)
    print("Open in browser: http://10.69.7.100:8000")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    logger.info("Starting Flask server on port 8000")
    app.run(host='0.0.0.0', port=8000, debug=False)