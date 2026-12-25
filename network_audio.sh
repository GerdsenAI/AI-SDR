#!/bin/bash
# Network Audio Streaming for RTL-SDR
# Streams police scanner audio over network
#
# Usage: ./network_audio.sh [frequency_mhz] [port] [public_host]
# Env:   AI_SDR_BIND (listen address, default 127.0.0.1)
#        AI_SDR_PUBLIC_HOST (hostname printed in the stream URL)

FREQ=${1:-155.025}  # Default to Scott Police
PORT=${2:-8080}     # HTTP streaming port
BIND="${AI_SDR_BIND:-127.0.0.1}"
PUBLIC_HOST="${AI_SDR_PUBLIC_HOST:-${3:-127.0.0.1}}"

echo "========================================"
echo "RTL-SDR NETWORK AUDIO STREAMER"
echo "========================================"
echo "Frequency: $FREQ MHz"
echo "Listen address: $BIND:$PORT"
echo "Stream URL: http://$PUBLIC_HOST:$PORT"
echo ""
echo "Open this URL in your browser or VLC:"
echo "http://$PUBLIC_HOST:$PORT"
echo ""
echo "LAN/remote: export AI_SDR_BIND=0.0.0.0 AI_SDR_PUBLIC_HOST=<this-host>"
echo "Press Ctrl+C to stop"
echo "========================================"

# Stop AI-SDR service
sudo systemctl stop ai-sdr.service 2>/dev/null

# Calculate frequency in Hz
FREQ_HZ=$(echo "$FREQ * 1000000" | bc | cut -d. -f1)

# Stream using rtl_fm and cvlc
rtl_fm -f $FREQ_HZ -M fm -s 24k -r 24k -g 50 -l 0 | \
    cvlc -vvv stream:///dev/stdin \
    --sout '#transcode{acodec=mp3,ab=128,channels=1}:standard{access=http,mux=mp3,dst='$BIND':'$PORT'}' \
    --no-sout-video --sout-keep