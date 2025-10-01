#!/usr/bin/env python3
"""
Configuration Module for AD-SDR
Loads settings from environment variables with sensible defaults
"""
import os
from pathlib import Path
from typing import Optional
import logging

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logger = logging.getLogger(__name__)


class Config:
    """Application configuration from environment variables"""
    
    # Application Settings
    APP_NAME = os.getenv('APP_NAME', 'AI-SDR')
    DEBUG = os.getenv('DEBUG', 'false').lower() in ('true', '1', 'yes')
    
    # Flask Settings
    FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
    FLASK_PORT = int(os.getenv('FLASK_PORT', '5000'))
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Stream Server Settings
    STREAM_HOST = os.getenv('STREAM_HOST', '0.0.0.0')
    STREAM_PORT = int(os.getenv('STREAM_PORT', '8000'))
    STREAM_IP = os.getenv('STREAM_IP', '10.69.7.100')  # Your current IP
    
    # Directory Settings
    BASE_DIR = os.getenv('BASE_DIR', '/opt/ai-sdr')
    LOGS_DIR = os.getenv('LOGS_DIR', os.path.join(BASE_DIR, 'logs'))
    RECORDINGS_DIR = os.getenv('RECORDINGS_DIR', os.path.join(BASE_DIR, 'recordings'))
    DATA_DIR = os.getenv('DATA_DIR', os.path.join(BASE_DIR, 'data'))
    
    # SDR Hardware Settings
    DEFAULT_FREQUENCY = float(os.getenv('DEFAULT_FREQUENCY', '100.0'))  # MHz
    DEFAULT_SAMPLE_RATE = float(os.getenv('DEFAULT_SAMPLE_RATE', '2.048'))  # MHz
    DEFAULT_GAIN = os.getenv('DEFAULT_GAIN', 'auto')
    
    # Audio Settings
    AUDIO_SAMPLE_RATE = int(os.getenv('AUDIO_SAMPLE_RATE', '24000'))
    AUDIO_BUFFER_SIZE = int(os.getenv('AUDIO_BUFFER_SIZE', '4096'))
    
    # Location Settings (for station finder)
    DEFAULT_ZIP_CODE = os.getenv('DEFAULT_ZIP_CODE', '')
    DEFAULT_LATITUDE = os.getenv('DEFAULT_LATITUDE', '')
    DEFAULT_LONGITUDE = os.getenv('DEFAULT_LONGITUDE', '')
    DEFAULT_COUNTRY = os.getenv('DEFAULT_COUNTRY', 'US')
    
    # API Keys (for AI features)
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
    
    # Feature Flags
    ENABLE_AI_STATION_FINDER = os.getenv('ENABLE_AI_STATION_FINDER', 'true').lower() in ('true', '1', 'yes')
    ENABLE_RECORDING = os.getenv('ENABLE_RECORDING', 'true').lower() in ('true', '1', 'yes')
    ENABLE_AUDIO_STREAMING = os.getenv('ENABLE_AUDIO_STREAMING', 'true').lower() in ('true', '1', 'yes')
    
    # Logging Settings
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT = os.getenv('LOG_FORMAT', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # CORS Settings
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*')
    
    @classmethod
    def init_directories(cls):
        """Create necessary directories if they don't exist"""
        directories = [
            cls.BASE_DIR,
            cls.LOGS_DIR,
            cls.RECORDINGS_DIR,
            cls.DATA_DIR
        ]
        
        for directory in directories:
            try:
                Path(directory).mkdir(parents=True, exist_ok=True)
                logger.info(f"Ensured directory exists: {directory}")
            except Exception as e:
                logger.warning(f"Could not create directory {directory}: {e}")
    
    @classmethod
    def get_log_file(cls, name: str) -> str:
        """Get path for a log file"""
        return os.path.join(cls.LOGS_DIR, f"{name}.log")
    
    @classmethod
    def get_recording_file(cls, filename: str) -> str:
        """Get path for a recording file"""
        return os.path.join(cls.RECORDINGS_DIR, filename)
    
    @classmethod
    def validate(cls):
        """Validate configuration and warn about missing values"""
        warnings = []
        
        if cls.SECRET_KEY == 'dev-secret-key-change-in-production':
            warnings.append("SECRET_KEY is using default value - set in production!")
        
        if cls.ENABLE_AI_STATION_FINDER and not (cls.OPENAI_API_KEY or cls.ANTHROPIC_API_KEY):
            warnings.append("AI Station Finder enabled but no API keys configured")
        
        if warnings:
            logger.warning("Configuration warnings:")
            for warning in warnings:
                logger.warning(f"  - {warning}")
        
        return len(warnings) == 0
    
    @classmethod
    def to_dict(cls) -> dict:
        """Convert config to dictionary (for API responses)"""
        return {
            'app_name': cls.APP_NAME,
            'debug': cls.DEBUG,
            'flask_port': cls.FLASK_PORT,
            'stream_port': cls.STREAM_PORT,
            'default_frequency': cls.DEFAULT_FREQUENCY,
            'default_sample_rate': cls.DEFAULT_SAMPLE_RATE,
            'default_gain': cls.DEFAULT_GAIN,
            'features': {
                'ai_station_finder': cls.ENABLE_AI_STATION_FINDER,
                'recording': cls.ENABLE_RECORDING,
                'audio_streaming': cls.ENABLE_AUDIO_STREAMING
            },
            'location': {
                'zip_code': cls.DEFAULT_ZIP_CODE,
                'country': cls.DEFAULT_COUNTRY
            }
        }


# Initialize directories on module load
try:
    Config.init_directories()
except Exception as e:
    logger.error(f"Failed to initialize directories: {e}")
