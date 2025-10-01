#!/bin/bash
# SDR Service Manager - Manages RTL-SDR device access between services

ACTION=$1
SERVICE=$2

# Function to stop all SDR services
stop_all_sdr() {
    echo "Stopping all SDR services..."
    sudo systemctl stop ai-sdr.service 2>/dev/null
    sudo systemctl stop readsb.service 2>/dev/null
    sudo pkill -f rtl_433 2>/dev/null
    sudo pkill -f rtl_fm 2>/dev/null
    sleep 2
}

# Function to start a specific service
start_service() {
    case $1 in
        ai-sdr)
            echo "Starting AI-SDR Controller..."
            sudo systemctl start ai-sdr.service
            ;;
        adsb|aircraft)
            echo "Starting ADS-B Aircraft Tracking..."
            sudo systemctl start readsb.service
            ;;
        433)
            echo "Starting 433MHz sensor monitoring..."
            rtl_433 -F json -M utc | tee /var/log/rtl_433.log &
            ;;
        *)
            echo "Unknown service: $1"
            echo "Available services: ai-sdr, adsb, 433"
            exit 1
            ;;
    esac
}

# Main logic
case $ACTION in
    start)
        if [ -z "$SERVICE" ]; then
            echo "Usage: $0 start <service>"
            echo "Services: ai-sdr, adsb, 433"
            exit 1
        fi
        stop_all_sdr
        start_service $SERVICE
        ;;
    stop)
        stop_all_sdr
        ;;
    status)
        echo "=== SDR Service Status ==="
        echo -n "AI-SDR: "
        systemctl is-active ai-sdr.service
        echo -n "ReadSB (ADS-B): "
        systemctl is-active readsb.service
        echo -n "RTL-433: "
        pgrep -f rtl_433 > /dev/null && echo "active" || echo "inactive"
        ;;
    *)
        echo "SDR Service Manager"
        echo "Usage: $0 {start|stop|status} [service]"
        echo ""
        echo "Commands:"
        echo "  start <service>  - Start specified SDR service (stops others first)"
        echo "  stop            - Stop all SDR services"
        echo "  status          - Show status of all SDR services"
        echo ""
        echo "Services:"
        echo "  ai-sdr   - AI-controlled SDR with web interface"
        echo "  adsb     - ADS-B aircraft tracking"
        echo "  433      - 433MHz sensor monitoring"
        exit 1
        ;;
esac