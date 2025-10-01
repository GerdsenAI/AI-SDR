#!/bin/bash
# Network Audio Streaming for RTL-SDR
# Streams police scanner audio over network

FREQ=${1:-155.025}  # Default to Scott Police
PORT=${2:-8080}     # HTTP streaming port

echo "========================================"
echo "RTL-SDR NETWORK AUDIO STREAMER"
echo "========================================"
echo "Frequency: $FREQ MHz"
echo "Stream URL: http://10.69.7.100:$PORT"
echo ""
echo "Open this URL in your browser or VLC:"
echo "http://10.69.7.100:$PORT"
echo ""
echo "Press Ctrl+C to stop"
echo "========================================"

# Stop AI-SDR service
sudo systemctl stop ai-sdr.service 2>/dev/null

# Calculate frequency in Hz
FREQ_HZ=$(echo "$FREQ * 1000000" | bc | cut -d. -f1)

# Stream using rtl_fm and cvlc
rtl_fm -f $FREQ_HZ -M fm -s 24k -r 24k -g 50 -l 0 | \
    cvlc -vvv stream:///dev/stdin \
    --sout '#transcode{acodec=mp3,ab=128,channels=1}:standard{access=http,mux=mp3,dst=0.0.0.0:'$PORT'}' \
    --no-sout-video --sout-keep