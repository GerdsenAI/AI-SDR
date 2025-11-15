#!/usr/bin/env python3
"""
Database Manager for Signal Logging
Stores signal detections, classifications, and recordings metadata
"""
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
import logging


class SignalDatabase:
    """Manages SQLite database for signal logging"""

    def __init__(self, db_path: str = "database/signals.db"):
        """
        Initialize database connection

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.conn = None
        self.cursor = None

        self.connect()
        self.create_tables()

    def connect(self) -> None:
        """Connect to database"""
        try:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row  # Enable column access by name
            self.cursor = self.conn.cursor()
            logging.info(f"Connected to database: {self.db_path}")
        except Exception as e:
            logging.error(f"Database connection error: {e}")

    def create_tables(self) -> None:
        """Create database tables if they don't exist"""
        # Signals table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                frequency_hz REAL NOT NULL,
                signal_strength_dbm REAL,
                snr_db REAL,
                bandwidth_hz REAL,
                modulation TEXT,
                classification TEXT,
                confidence REAL,
                notes TEXT,
                recording_path TEXT
            )
        ''')

        # Frequency bands table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS frequency_bands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                start_freq_hz REAL NOT NULL,
                end_freq_hz REAL NOT NULL,
                description TEXT,
                typical_uses TEXT
            )
        ''')

        # Recordings table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS recordings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                frequency_hz REAL NOT NULL,
                sample_rate REAL NOT NULL,
                duration_sec REAL NOT NULL,
                file_path TEXT NOT NULL,
                file_size_bytes INTEGER,
                format TEXT,
                metadata TEXT
            )
        ''')

        # AI classifications table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS ai_classifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_id INTEGER,
                timestamp TEXT NOT NULL,
                model_name TEXT,
                classification TEXT NOT NULL,
                confidence REAL,
                details TEXT,
                FOREIGN KEY (signal_id) REFERENCES signals (id)
            )
        ''')

        self.conn.commit()

    def log_signal(self,
                  frequency_hz: float,
                  signal_strength_dbm: float = None,
                  snr_db: float = None,
                  bandwidth_hz: float = None,
                  modulation: str = None,
                  classification: str = None,
                  confidence: float = None,
                  notes: str = None,
                  recording_path: str = None) -> int:
        """
        Log a signal detection

        Returns:
            Signal ID
        """
        try:
            self.cursor.execute('''
                INSERT INTO signals (
                    timestamp, frequency_hz, signal_strength_dbm, snr_db,
                    bandwidth_hz, modulation, classification, confidence,
                    notes, recording_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().isoformat(),
                frequency_hz,
                signal_strength_dbm,
                snr_db,
                bandwidth_hz,
                modulation,
                classification,
                confidence,
                notes,
                recording_path
            ))

            self.conn.commit()
            return self.cursor.lastrowid

        except Exception as e:
            logging.error(f"Error logging signal: {e}")
            return -1

    def log_recording(self,
                     frequency_hz: float,
                     sample_rate: float,
                     duration_sec: float,
                     file_path: str,
                     file_size_bytes: int = 0,
                     format: str = "IQ",
                     metadata: Dict = None) -> int:
        """
        Log a recording

        Returns:
            Recording ID
        """
        try:
            metadata_json = json.dumps(metadata) if metadata else None

            self.cursor.execute('''
                INSERT INTO recordings (
                    timestamp, frequency_hz, sample_rate, duration_sec,
                    file_path, file_size_bytes, format, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().isoformat(),
                frequency_hz,
                sample_rate,
                duration_sec,
                file_path,
                file_size_bytes,
                format,
                metadata_json
            ))

            self.conn.commit()
            return self.cursor.lastrowid

        except Exception as e:
            logging.error(f"Error logging recording: {e}")
            return -1

    def log_ai_classification(self,
                             signal_id: int,
                             model_name: str,
                             classification: str,
                             confidence: float = None,
                             details: str = None) -> int:
        """
        Log an AI classification

        Returns:
            Classification ID
        """
        try:
            self.cursor.execute('''
                INSERT INTO ai_classifications (
                    signal_id, timestamp, model_name, classification,
                    confidence, details
                ) VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                signal_id,
                datetime.now().isoformat(),
                model_name,
                classification,
                confidence,
                details
            ))

            self.conn.commit()
            return self.cursor.lastrowid

        except Exception as e:
            logging.error(f"Error logging AI classification: {e}")
            return -1

    def get_recent_signals(self, limit: int = 100) -> List[Dict]:
        """Get recent signal detections"""
        try:
            self.cursor.execute('''
                SELECT * FROM signals
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (limit,))

            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]

        except Exception as e:
            logging.error(f"Error fetching signals: {e}")
            return []

    def search_signals(self,
                      frequency_min: float = None,
                      frequency_max: float = None,
                      modulation: str = None,
                      classification: str = None,
                      limit: int = 100) -> List[Dict]:
        """Search signals with filters"""
        try:
            query = "SELECT * FROM signals WHERE 1=1"
            params = []

            if frequency_min is not None:
                query += " AND frequency_hz >= ?"
                params.append(frequency_min)

            if frequency_max is not None:
                query += " AND frequency_hz <= ?"
                params.append(frequency_max)

            if modulation is not None:
                query += " AND modulation = ?"
                params.append(modulation)

            if classification is not None:
                query += " AND classification = ?"
                params.append(classification)

            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)

            self.cursor.execute(query, params)

            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]

        except Exception as e:
            logging.error(f"Error searching signals: {e}")
            return []

    def get_statistics(self) -> Dict:
        """Get database statistics"""
        try:
            stats = {}

            # Total signals
            self.cursor.execute("SELECT COUNT(*) FROM signals")
            stats['total_signals'] = self.cursor.fetchone()[0]

            # Total recordings
            self.cursor.execute("SELECT COUNT(*) FROM recordings")
            stats['total_recordings'] = self.cursor.fetchone()[0]

            # Most common frequency (rounded to MHz)
            self.cursor.execute('''
                SELECT ROUND(frequency_hz / 1000000, 1) as freq_mhz, COUNT(*) as count
                FROM signals
                GROUP BY freq_mhz
                ORDER BY count DESC
                LIMIT 1
            ''')
            row = self.cursor.fetchone()
            if row:
                stats['most_common_frequency_mhz'] = row[0]
                stats['most_common_frequency_count'] = row[1]

            # Most common modulation
            self.cursor.execute('''
                SELECT modulation, COUNT(*) as count
                FROM signals
                WHERE modulation IS NOT NULL
                GROUP BY modulation
                ORDER BY count DESC
                LIMIT 1
            ''')
            row = self.cursor.fetchone()
            if row:
                stats['most_common_modulation'] = row[0]

            return stats

        except Exception as e:
            logging.error(f"Error getting statistics: {e}")
            return {}

    def close(self) -> None:
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logging.info("Database connection closed")


# Global database instance
_db_instance: Optional[SignalDatabase] = None


def get_database() -> SignalDatabase:
    """Get global database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = SignalDatabase()
    return _db_instance
