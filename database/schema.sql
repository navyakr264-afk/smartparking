-- Database Schema for Smart Parking Management System

-- Drop tables if they exist to start fresh
DROP TABLE IF EXISTS parking_status;
DROP TABLE IF EXISTS parking_logs;

-- Table to store the current overall status of the parking lot
CREATE TABLE parking_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    total_slots INTEGER NOT NULL DEFAULT 10,
    occupied_slots INTEGER NOT NULL DEFAULT 0,
    available_slots INTEGER NOT NULL DEFAULT 10,
    status TEXT NOT NULL DEFAULT 'AVAILABLE',
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table to store activity logs of vehicle entry and exit events
CREATE TABLE parking_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL, -- 'ENTRY' or 'EXIT'
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Seed initial status row
INSERT INTO parking_status (total_slots, occupied_slots, available_slots, status)
VALUES (10, 0, 10, 'AVAILABLE');
