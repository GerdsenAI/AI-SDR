#!/bin/bash
# Network Audio Streaming for RTL-SDR
# Streams police scanner audio over network
#
# Usage: ./network_audio.sh [frequency_mhz] [port]
# Environment:
#   STREAM_HOST       Hostname or IP printed in the stream URL
#                     (default: detected host, else 127.0.0.1)
#   STREAM_PORT       HTTP streaming port when argv[2] is omitted (default: 8080)
#   STREAM_BIND_HOST  Address VLC listens on (default: 0.0.0.0)

FREQ=${1:-155.025}  # Default to Scott Police
PORT=${2:-${STREAM_PORT:-8080}}     # HTTP streaming port
BIND_HOST="${STREAM_BIND_HOST:-0.0.0.0}"

resolve_display_host() {
    if [ -n "${STREAM_HOST:-}" ]; then
        printf '%s\n' "$STREAM_HOST"
        return
    fi
    local host=""
    if command -v ip >/dev/null 2>&1; then
        host=$(ip -4 route get 192.0.2.1 2>/dev/null | awk '{for (i=1; i<=NF; i++) if ($i=="src") {print $(i+1); exit}}')
    fi
    if [ -z "$host" ] && command -v hostname >/dev/null 2>&1; then
        host=$(hostname -I 2>/dev/null | awk '{print $1}')
    fi
    printf '%s\n' "${host:-127.0.0.1}"
}

format_stream_url() {
    local host="$1"
    local port="$2"
    case "$host" in
        \[*\]) ;;
        *:*) host="[$host]" ;;
    esac
    printf 'http://%s:%s\n' "$host" "$port"
}

DISPLAY_HOST=$(resolve_display_host)
STREAM_URL=$(format_stream_url "$DISPLAY_HOST" "$PORT")

echo "========================================"
echo "RTL-SDR NETWORK AUDIO STREAMER"
echo "========================================"
echo "Frequency: $FREQ MHz"
echo "Stream URL: $STREAM_URL"
echo ""
echo "Open this URL in your browser or VLC:"
echo "$STREAM_URL"
echo ""
echo "Set STREAM_HOST to override the printed address."
echo "Set STREAM_BIND_HOST to override the listen address (default 0.0.0.0)."
echo "Press Ctrl+C to stop"
echo "========================================"

# Stop AI-SDR service
sudo systemctl stop ai-sdr.service 2>/dev/null

# Calculate frequency in Hz
FREQ_HZ=$(echo "$FREQ * 1000000" | bc | cut -d. -f1)

# Stream using rtl_fm and cvlc
rtl_fm -f $FREQ_HZ -M fm -s 24k -r 24k -g 50 -l 0 | \
    cvlc -vvv stream:///dev/stdin \
    --sout '#transcode{acodec=mp3,ab=128,channels=1}:standard{access=http,mux=mp3,dst='$BIND_HOST':'$PORT'}' \
    --no-sout-video --sout-keep
