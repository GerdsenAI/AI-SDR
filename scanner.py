#!/usr/bin/env python3
"""
Police Scanner with Audio Output
"""
import subprocess
import sys
import signal
import time
import logging
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/opt/ai-sdr/logs/scanner.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Lafayette emergency frequencies
FREQUENCIES = {
    'scott': {'freq': 155.025, 'name': 'Scott Police Dispatch'},
    'fire': {'freq': 154.220, 'name': 'Fire Department Paging'},
    'carencro': {'freq': 154.085, 'name': 'Carencro VFD'},
    'sheriff': {'freq': 854.9625, 'name': 'Parish Sheriff (800MHz)'},
    'lafayette_pd': {'freq': 855.2125, 'name': 'Lafayette Police (800MHz)'},
    'lafayette_fd': {'freq': 855.4625, 'name': 'Lafayette Fire (800MHz)'},
    'ul_police': {'freq': 866.5125, 'name': 'UL Lafayette Police'},
    'emergency': {'freq': 866.0125, 'name': 'Emergency Operations'},
    'weather': {'freq': 162.475, 'name': 'NOAA Weather Radio'}
}

def signal_handler(sig, frame):
    print('\n\nStopping scanner...')
    sys.exit(0)

def scan_and_play(preset='scott'):
    """Scan for active frequency and play audio"""
    
    # Get frequency
    if preset in FREQUENCIES:
        freq = FREQUENCIES[preset]['freq']
        name = FREQUENCIES[preset]['name']
        logger.info(f"Starting scanner on preset '{preset}': {name} ({freq} MHz)")
    else:
        try:
            freq = float(preset)
            name = f"{freq} MHz"
            logger.info(f"Starting scanner on custom frequency: {freq} MHz")
        except:
            logger.error(f"Unknown preset: {preset}")
            print(f"Unknown preset: {preset}")
            print("Available presets:", ', '.join(FREQUENCIES.keys()))
            return
    
    print("=" * 50)
    print("LAFAYETTE POLICE/EMERGENCY SCANNER")
    print("=" * 50)
    print(f"Tuning to: {name}")
    print(f"Frequency: {freq} MHz")
    print("\nAudio Output: Headphone jack (3.5mm)")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    # Stop AI-SDR service
    subprocess.run(['sudo', 'systemctl', 'stop', 'ai-sdr.service'], 
                   capture_output=True)
    time.sleep(1)
    
    # Calculate frequency in Hz
    freq_hz = int(freq * 1000000)
    
    # Determine modulation based on frequency
    if freq > 800:  # 800 MHz band
        modulation = 'fm'
        sample_rate = '12k'
    elif 162 <= freq <= 163:  # NOAA Weather
        modulation = 'fm'
        sample_rate = '12k'
    elif 154 <= freq <= 156:  # VHF public safety
        modulation = 'fm'
        sample_rate = '12k'
    else:
        modulation = 'wbfm'  # Wide FM for broadcast
        sample_rate = '200k'
    
    # Build rtl_fm command
    rtl_cmd = [
        'rtl_fm',
        '-f', str(freq_hz),
        '-M', modulation,
        '-s', sample_rate,
        '-g', '50',  # Gain
        '-l', '0',   # Squelch level
        '-E', 'deemp'  # De-emphasis filter
    ]
    
    # Build aplay command - try HDMI output first
    if sample_rate == '200k':
        aplay_cmd = ['aplay', '-D', 'plughw:1,0', '-r', '48000', '-f', 'S16_LE', '-t', 'raw', '-c', '1']
        rtl_cmd.extend(['-r', '48000'])  # Resample for wide FM
    else:
        aplay_cmd = ['aplay', '-D', 'plughw:1,0', '-r', '12000', '-f', 'S16_LE', '-t', 'raw', '-c', '1']
    
    print(f"\nStarting audio stream...")
    print(f"If no audio, check:")
    print("1. Volume: 'alsamixer' to adjust")
    print("2. Output: Headphone jack connected")
    print("3. Signal: Strong enough signal on frequency")
    
    try:
        # Create pipes
        logger.info(f"Starting rtl_fm with command: {' '.join(rtl_cmd)}")
        rtl_process = subprocess.Popen(rtl_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        logger.info(f"Starting aplay with command: {' '.join(aplay_cmd)}")
        aplay_process = subprocess.Popen(aplay_cmd, stdin=rtl_process.stdout, stderr=subprocess.DEVNULL)
        
        logger.info("Audio streaming active")
        # Wait for processes
        rtl_process.stdout.close()
        aplay_process.communicate()
        
    except KeyboardInterrupt:
        logger.info("Scanner stopped by user")
        print("\nStopping...")
    except Exception as e:
        logger.error(f"Scanner error: {e}")
        print(f"Error: {e}")
    finally:
        # Clean up
        try:
            rtl_process.terminate()
            aplay_process.terminate()
            logger.info("Scanner processes terminated")
        except Exception as e:
            logger.error(f"Error terminating processes: {e}")
        
        # Restart AI-SDR service
        logger.info("Restarting AI-SDR service")
        print("\nRestarting AI-SDR service...")
        subprocess.run(['sudo', 'systemctl', 'start', 'ai-sdr.service'], 
                       capture_output=True)

def main():
    signal.signal(signal.SIGINT, signal_handler)
    
    if len(sys.argv) > 1:
        preset = sys.argv[1].lower()
    else:
        print("\nAvailable stations:")
        for key, val in FREQUENCIES.items():
            print(f"  {key:12} - {val['name']} ({val['freq']} MHz)")
        print("\nUsage: python3 scanner.py [preset or frequency]")
        print("Example: python3 scanner.py scott")
        print("         python3 scanner.py 155.025")
        return
    
    scan_and_play(preset)

if __name__ == '__main__':
    main()