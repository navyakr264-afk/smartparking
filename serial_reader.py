#!/usr/bin/env python3
"""
Smart Parking Management System - Serial Reader Service
Author: Antigravity AI
Description:
    Reads serial communication from Arduino Uno, parses vehicle entry/exit
    events and parking counts, and updates the SQLite database. Includes a
    robust simulation mode fallback if the physical Arduino is not connected.
"""

import os
import re
import sys
import time
import sqlite3
import argparse
import random
from datetime import datetime

# Path Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database', 'parking.db')
SCHEMA_PATH = os.path.join(BASE_DIR, 'database', 'schema.sql')

# Make sure database directory exists
os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)

# Parse Arguments
parser = argparse.ArgumentParser(description="Arduino Serial Reader for Smart Parking System")
parser.add_argument('--port', type=str, default='COM3', help='Serial port (e.g. COM3, /dev/ttyACM0)')
parser.add_argument('--baud', type=int, default=9600, help='Serial baud rate (default: 9600)')
parser.add_argument('--simulate', action='store_true', help='Force run in simulation mode')
args = parser.parse_args()


def init_db():
    """Initializes the database if it doesn't exist or is empty."""
    db_exists = os.path.exists(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if tables exist
    try:
        cursor.execute("SELECT count(name) FROM sqlite_master WHERE type='table' AND name='parking_status';")
        tables_exist = cursor.fetchone()[0] > 0
    except sqlite3.Error:
        tables_exist = False

    if not db_exists or not tables_exist:
        print("[DB] Initializing database using schema.sql...")
        if os.path.exists(SCHEMA_PATH):
            with open(SCHEMA_PATH, 'r') as f:
                schema_sql = f.read()
            cursor.executescript(schema_sql)
            conn.commit()
            print("[DB] Database initialized successfully.")
        else:
            print(f"[ERROR] Schema file not found at {SCHEMA_PATH}. Cannot initialize database.")
            sys.exit(1)
    else:
        print("[DB] Database already initialized and connected.")
    
    conn.close()


def update_database(event_type, occupied, available, total=10):
    """
    Safely updates the parking status and inserts an activity log.
    Ensures capacity constraints (FR-3):
    - Occupied slots cannot exceed total capacity.
    - Occupied slots cannot become negative.
    """
    # Clamp occupied slots to capacity constraints
    occupied = max(0, min(occupied, total))
    available = total - occupied
    status = 'FULL' if occupied >= total else 'AVAILABLE'

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Update current status (always row ID 1)
        cursor.execute("""
            UPDATE parking_status 
            SET total_slots = ?, 
                occupied_slots = ?, 
                available_slots = ?, 
                status = ?, 
                last_updated = ?
            WHERE id = 1
        """, (total, occupied, available, status, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

        # Log event if valid
        if event_type in ['ENTRY', 'EXIT']:
            cursor.execute("""
                INSERT INTO parking_logs (event_type, timestamp)
                VALUES (?, ?)
            """, (event_type, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

        conn.commit()
        conn.close()
        print(f"[DB Update] Event: {event_type} | Occupied: {occupied}/{total} | Available: {available} | Status: {status}")
    except sqlite3.Error as e:
        print(f"[DB Error] Failed to update database: {e}")


def run_simulation():
    """
    Simulates the Arduino Uno board output and updates database.
    Useful for testing and presentation when hardware is offline.
    """
    print("\n" + "="*50)
    print("        RUNNING IN ARDUINO SIMULATION MODE")
    print("   (Simulating serial output and database updates)")
    print("="*50 + "\n")

    # Initial state
    total_slots = 10
    occupied_slots = 0
    available_slots = 10

    # Print startup message
    print("SMART PARKING SYSTEM")
    print(f"Total Slots: {total_slots}\n")
    update_database('SYSTEM_INIT', occupied_slots, available_slots, total_slots)

    while True:
        try:
            # Sleep a random interval between 8 and 15 seconds
            time.sleep(random.randint(8, 15))

            # Decide on entry or exit
            # If empty, must enter. If full, must exit. Otherwise, random.
            if occupied_slots == 0:
                action = 'ENTRY'
            elif occupied_slots == total_slots:
                action = 'EXIT'
            else:
                action = 'ENTRY' if random.random() < 0.6 else 'EXIT'

            if action == 'ENTRY':
                occupied_slots += 1
                available_slots -= 1
                print("Vehicle Entered")
                print(f"Occupied Slots: {occupied_slots}")
                print(f"Available Slots: {available_slots}\n")
                update_database('ENTRY', occupied_slots, available_slots, total_slots)
            else:
                occupied_slots -= 1
                available_slots += 1
                print("Vehicle Exited")
                print(f"Occupied Slots: {occupied_slots}")
                print(f"Available Slots: {available_slots}\n")
                update_database('EXIT', occupied_slots, available_slots, total_slots)

        except KeyboardInterrupt:
            print("\nSimulation stopped by user.")
            break


def run_serial_reader():
    """
    Connects to the Arduino via Serial port, reads, parses line-by-line
    and updates the database. Falls back to simulation if port is unavailable.
    """
    import serial  # Import here so pyserial is only strictly required for hardware mode

    print(f"[Serial] Attempting to connect to Arduino on {args.port} at {args.baud} baud...")
    
    # State tracking
    total_slots = 10
    occupied_slots = 0
    available_slots = 10
    
    # Simple regex patterns for parsing
    total_pattern = re.compile(r"Total Slots:\s*(\d+)")
    occupied_pattern = re.compile(r"Occupied Slots:\s*(\d+)")
    available_pattern = re.compile(r"Available Slots:\s*(\d+)")

    last_event = None

    try:
        ser = serial.Serial(args.port, args.baud, timeout=2)
        print(f"[Serial] Successfully connected to {args.port}!")
        
        while True:
            try:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if not line:
                    continue

                print(f"[Serial Read] {line}")

                # Detect vehicle events
                if "Vehicle Entered" in line:
                    last_event = 'ENTRY'
                elif "Vehicle Exited" in line:
                    last_event = 'EXIT'

                # Extract numbers
                total_match = total_pattern.search(line)
                if total_match:
                    total_slots = int(total_match.group(1))

                occupied_match = occupied_pattern.search(line)
                if occupied_match:
                    occupied_slots = int(occupied_match.group(1))
                    
                available_match = available_pattern.search(line)
                if available_match:
                    available_slots = int(available_match.group(1))
                    
                    # Update database when available slots are printed (which is the last line of an event group)
                    update_database(last_event or 'UPDATE', occupied_slots, available_slots, total_slots)
                    last_event = None  # Reset event type for next read

            except serial.SerialException as se:
                print(f"\n[Serial Error] Disconnected or error during reading: {se}")
                print("[Serial] Attempting to reconnect in 5 seconds...")
                time.sleep(5)
                # Attempt to reopen
                try:
                    ser.close()
                    ser = serial.Serial(args.port, args.baud, timeout=2)
                    print("[Serial] Reconnected successfully!")
                except Exception as e:
                    print(f"[Serial] Reconnection failed: {e}")
                    
    except serial.SerialException as e:
        print(f"\n[Serial Error] Could not open serial port {args.port}: {e}")
        print("[Serial] Switching automatically to SIMULATION MODE for testing...")
        run_simulation()


if __name__ == '__main__':
    # Initialize the database
    init_db()

    if args.simulate:
        run_simulation()
    else:
        try:
            import serial
            run_serial_reader()
        except ImportError:
            print("[Dependency Warning] 'pyserial' package not found.")
            print("[Dependency Info] To use physical hardware, install with: pip install pyserial")
            print("[Serial] Switching automatically to SIMULATION MODE...")
            run_simulation()
        except KeyboardInterrupt:
            print("\nService stopped.")
            sys.exit(0)
