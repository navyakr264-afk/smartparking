#!/usr/bin/env python3
"""
Smart Parking Management System - Flask Web Backend
Author: Antigravity AI
Description:
    Web server running Flask. Serves the responsive real-time dashboard UI,
    exposes APIs to get the current status and event logs, and hosts a simulation 
    endpoint to trigger manual mock entries/exits.
"""

import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, jsonify, request

# Path Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database', 'parking.db')
SCHEMA_PATH = os.path.join(BASE_DIR, 'database', 'schema.sql')

app = Flask(__name__)

def init_db():
    """Ensures database is initialized. Matches serial_reader.py's self-healing logic."""
    os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)
    db_exists = os.path.exists(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT count(name) FROM sqlite_master WHERE type='table' AND name='parking_status';")
        tables_exist = cursor.fetchone()[0] > 0
    except sqlite3.Error:
        tables_exist = False

    if not db_exists or not tables_exist:
        print("[Flask DB] Database empty or missing. Initializing from schema...")
        if os.path.exists(SCHEMA_PATH):
            with open(SCHEMA_PATH, 'r') as f:
                schema_sql = f.read()
            cursor.executescript(schema_sql)
            conn.commit()
            print("[Flask DB] Database initialized successfully.")
        else:
            print(f"[Flask DB ERROR] schema.sql not found at {SCHEMA_PATH}.")
    else:
        print("[Flask DB] Connected successfully.")
    
    conn.close()


def get_db_connection():
    """Returns a new SQLite connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Returns rows as dictionary-like objects
    return conn


@app.route('/')
def dashboard():
    """Serves the main dashboard page."""
    return render_template('index.html')


@app.route('/status', methods=['GET'])
@app.route('/api/status', methods=['GET'])
def get_status():
    """
    Returns the current parking occupancy status.
    Format matching TRD spec:
    {
        "total": 10,
        "occupied": 4,
        "available": 6,
        "status": "AVAILABLE"
    }
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT total_slots, occupied_slots, available_slots, status, last_updated FROM parking_status WHERE id = 1")
        row = cursor.fetchone()
        conn.close()

        if row:
            return jsonify({
                "total": row["total_slots"],
                "occupied": row["occupied_slots"],
                "available": row["available_slots"],
                "status": row["status"],
                "last_updated": row["last_updated"]
            })
        else:
            return jsonify({"error": "Parking status record not initialized"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/logs', methods=['GET'])
@app.route('/api/logs', methods=['GET'])
def get_logs():
    """
    Returns the recent parking logs.
    Includes count of events for easy dashboard visualization.
    """
    try:
        limit = request.args.get('limit', default=10, type=int)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, event_type, timestamp FROM parking_logs ORDER BY id DESC LIMIT ?", (limit,))
        rows = cursor.fetchall()
        conn.close()

        logs = []
        for r in rows:
            logs.append({
                "id": r["id"],
                "event_type": r["event_type"],
                "timestamp": r["timestamp"]
            })
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/simulate', methods=['POST'])
def simulate_event():
    """
    API endpoint allowing frontend actions to trigger simulation directly.
    Accepts JSON: {"event": "ENTRY"} or {"event": "EXIT"}.
    Enforces FR-3 Capacity Management boundaries (0 <= occupied <= total).
    """
    try:
        data = request.get_json() or {}
        event_type = data.get('event')
        
        if event_type not in ['ENTRY', 'EXIT']:
            return jsonify({"error": "Invalid event. Must be 'ENTRY' or 'EXIT'."}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get current occupancy state
        cursor.execute("SELECT total_slots, occupied_slots, available_slots FROM parking_status WHERE id = 1")
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return jsonify({"error": "Parking status record not initialized"}), 500
            
        total = row["total_slots"]
        occupied = row["occupied_slots"]
        
        # Compute new state
        if event_type == 'ENTRY':
            if occupied >= total:
                conn.close()
                return jsonify({"error": "Parking lot is full. Cannot enter.", "status": "FULL"}), 400
            occupied += 1
        else:  # EXIT
            if occupied <= 0:
                conn.close()
                return jsonify({"error": "Parking lot is empty. Cannot exit."}), 400
            occupied -= 1
            
        available = total - occupied
        status = 'FULL' if occupied >= total else 'AVAILABLE'
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Write to Database
        cursor.execute("""
            UPDATE parking_status 
            SET occupied_slots = ?, 
                available_slots = ?, 
                status = ?, 
                last_updated = ?
            WHERE id = 1
        """, (occupied, available, status, timestamp))
        
        cursor.execute("""
            INSERT INTO parking_logs (event_type, timestamp)
            VALUES (?, ?)
        """, (event_type, timestamp))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "event": event_type,
            "total": total,
            "occupied": occupied,
            "available": available,
            "status": status,
            "last_updated": timestamp
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    # Guarantee db is initialized
    init_db()
    
    # Run server on port 5000 (accessible on local network)
    print("\n" + "="*50)
    print("      SMART PARKING WEB SERVER STARTED RUNNING")
    print("   Open in browser: http://127.0.0.1:5000")
    print("="*50 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=True)
