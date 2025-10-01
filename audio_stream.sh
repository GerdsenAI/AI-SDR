#!/bin/bash
# RTL-SDR Audio Streaming Script
# Demodulates FM signals and plays audio through speakers

FREQUENCY=${1:-155.025}  # Default to Scott Police
MODULATION=${2:-fm}      # fm, am, usb, lsb
VOLUME=${3:-100}         # Volume percentage

echo "==================================="
echo "RTL-SDR Audio Streaming"
echo "==================================="
echo "Frequency: $FREQUENCY MHz"
echo "Modulation: ${MODULATION^^}"
echo "Volume: $VOLUME%"
echo ""
echo "Press Ctrl+C to stop"
echo "==================================="

# Stop AI-SDR service to free the device
sudo systemctl stop ai-sdr.service 2>/dev/null

# Lafayette Emergency Frequencies
case "$FREQUENCY" in
    "police"|"scott")
        FREQUENCY=155.025
        echo "Tuning to Scott Police Dispatch (155.025 MHz)"
        ;;
    "fire")
        FREQUENCY=154.220
        echo "Tuning to Fire Department Paging (154.220 MHz)"
        ;;
    "sheriff")
        FREQUENCY=854.9625
        echo "Tuning to Parish Sheriff (854.9625 MHz)"
        ;;
    "weather")
        FREQUENCY=162.475
        echo "Tuning to NOAA Weather (162.475 MHz)"
        ;;
esac

# Calculate frequency in Hz
FREQ_HZ=$(echo "$FREQUENCY * 1000000" | bc | cut -d. -f1)

# Set audio output device (0 = headphone jack, 1 = HDMI0, 2 = HDMI1)
amixer cset numid=3 0 2>/dev/null  # Use headphone jack

# Set volume
amixer set Master ${VOLUME}% 2>/dev/null

# Start streaming based on modulation type
case "$MODULATION" in
    fm|FM)
        # FM narrow band (for police/emergency)
        rtl_fm -f ${FREQ_HZ} -M fm -s 12k -g 50 -l 0 -E deemp | \
            aplay -r 12k -f S16_LE -t raw -c 1 -V mono
        ;;
    wfm|WFM)
        # FM wide band (for broadcast FM radio)
        rtl_fm -f ${FREQ_HZ} -M wbfm -s 200k -r 48k -g 50 | \
            aplay -r 48k -f S16_LE -t raw -c 1 -V mono
        ;;
    am|AM)
        # AM demodulation
        rtl_fm -f ${FREQ_HZ} -M am -s 12k -g 50 -l 0 | \
            aplay -r 12k -f S16_LE -t raw -c 1 -V mono
        ;;
    *)
        echo "Unknown modulation: $MODULATION"
        echo "Use: fm, wfm, or am"
        exit 1
        ;;
esac