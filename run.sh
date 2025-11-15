#!/bin/bash
# AI-SDR Launcher Script
# Activates virtual environment and launches the application

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Launch application
python main.py
