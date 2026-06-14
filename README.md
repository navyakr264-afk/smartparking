# IoT-Based Smart Parking Management System (Bhoomi)

This is a complete, production-quality implementation of the **Bhoomi Smart Parking Management System** using an Arduino Uno, ultrasonic sensors, a Python serial reader service, an SQLite database, and a Flask-based web dashboard.

---

## System Architecture

```
  +--------------------------+
  | Arduino Uno + Sensors    | (Entry: TRIG=D2, ECHO=D3 | Exit: TRIG=D4, ECHO=D5)
  +--------------------------+
               │
               ▼ (USB Serial Port @ 9600 Baud)
  +--------------------------+
  | Python Serial Reader     | (serial_reader.py - parses text & updates DB)
  +--------------------------+
               │
               ▼ (SQLite Database: database/parking.db)
  +--------------------------+
  | Flask Backend API        | (app.py - serves REST endpoints & index.html)
  +--------------------------+
               │
               ▼ (Web Clients)
  +--------------------------+
  | Web Dashboard UI         | (Bootstrap 5 + Custom Glassmorphic Dark Styling)
  +--------------------------+
```

---

## Features

1. **Dual-Process Isolation**: The serial reader service runs as a separate process from the Flask web API. This prevents conflicts with Flask's auto-reloader and avoids port contention.
2. **High-Fidelity Simulation Mode**: No physical Arduino? Run the serial reader in simulation mode (`--simulate`). It will print mock Arduino outputs to the terminal and update the database automatically. You can also trigger simulated entry/exit events directly from the dashboard UI!
3. **Capacity Boundaries (FR-3)**: Occupancy is strictly clamped between `0` and `10` slots in both database update transactions and simulation runs.
4. **Real-time Responsive UI**: Dashboard polls endpoints and updates the Visual Parking Map grid and activity list asynchronously every 1.5 seconds. DOM updates are cached to prevent flickering.
5. **Robust Reconnection**: If the serial reader service experiences an Arduino disconnection, it catches the exception and attempts reconnection every 5 seconds without crashing.

---

## Hardware Configuration (Reference Only)

The hardware is already configured and wired as follows:

*   **Microcontroller**: Arduino Uno
*   **Sensors**: Two HC-SR04 Ultrasonic Sensors (Entry and Exit)
*   **Baud Rate**: 9600
*   **Wiring Scheme**:
    *   **Entry Sensor**: `TRIG` -> Arduino Digital Pin `2`, `ECHO` -> Arduino Digital Pin `3`
    *   **Exit Sensor**: `TRIG` -> Arduino Digital Pin `4`, `ECHO` -> Arduino Digital Pin `5`
    *   **Power**: Both sensors are connected to the Arduino `5V` and `GND` lines.

---

## Software Directory Structure

```
smart_parking/
├── app.py                     # Flask Web Application (API + Dashboard Router)
├── serial_reader.py           # Standalone Python Serial Reader Service
├── requirements.txt           # Python dependencies list
├── README.md                  # Setup, Wiring, and Operational Guide
├── database/
│   ├── schema.sql             # Database table structure initialization
│   └── parking.db             # Generated SQLite database file
├── templates/
│   └── index.html             # Dashboard frontend layout
└── static/
    ├── css/
    │   └── style.css          # Glassmorphic dark theme and custom animations
    └── js/
        └── script.js          # REST API polling, Map rendering, and Simulation triggers
```

---

## Setup and Installation

### 1. Prerequisites
- **Python 3.8+** installed.
- USB-to-Serial drivers for your Arduino Uno installed (usually automatically configured).

### 2. Dependencies
Open your terminal inside the `smart_parking` folder and run:
```bash
pip install -r requirements.txt
```
*(Note: If you plan to run only in simulation mode without hardware, `pyserial` is not required, but it is included in requirements.txt).*

---

## How to Run

Because this system uses a dual-process architecture, you will launch two services:

### Step 1: Start the Database & Flask Web Server
In your first terminal window, run:
```bash
python app.py
```
*   This will automatically check and initialize the database `database/parking.db`.
*   The web dashboard will be available at **`http://127.0.0.1:5000`** in your browser.

### Step 2: Start the Serial Reader Service
In your second terminal window, run:

#### Option A: Running with physical Arduino hardware
Specify the COM port where your Arduino Uno is connected (e.g., `COM3` on Windows, `/dev/ttyACM0` on Linux):
```bash
python serial_reader.py --port COM3
```

#### Option B: Running in Simulation Mode (No hardware required)
If you do not have the physical hardware connected, run:
```bash
python serial_reader.py --simulate
```
*   This initiates mock entry and exit events at random intervals of 8 to 15 seconds.
*   You will see simulated serial printing on your terminal matching the Arduino outputs, and the database will update in real-time.

---

## Testing and Verification Procedure

### 1. Verification of Simulation Mode
1. Start `python app.py` and `python serial_reader.py --simulate`.
2. Open `http://127.0.0.1:5000` in your browser.
3. Observe that every 8-15 seconds, a "Vehicle Entered" or "Vehicle Exited" message prints in the serial reader terminal.
4. Verify that the dashboard's "Occupied Slots" and "Available Slots" numbers change in real-time, the progress bars resize, and new logs appear instantly in the "Activity Logs" table.
5. Watch the "Visual Parking Map" slots light up red (occupied) and green (free) sequentially matching the occupied slot count.

### 2. Verification of UI Simulation Buttons
1. Scroll to the bottom of the Web Dashboard to find the **Demonstration & Simulation Console**.
2. Click the **Simulate Entry** button.
3. Observe that occupied slots increase by 1 instantly, and a new `VEHICLE ENTERED` event is appended at the top of the logs table.
4. Click **Simulate Exit** and observe that occupied slots decrease by 1, and a `VEHICLE EXITED` log is appended.
5. **Capacity Boundary Testing**:
    *   Click **Simulate Exit** repeatedly until occupied slots are `0`. Click it once more; verify that the count remains at `0` (negative numbers blocked), and the button displays a red temporary warning state showing the error.
    *   Click **Simulate Entry** repeatedly until occupied slots are `10`. Verify the lot status glows red as `FULL`. Click it once more; verify that the count remains at `10` (does not exceed capacity), and the button displays a warning "Parking lot is full".

### 3. Verification of Reconnection Handling
1. Start the serial reader with a physical Arduino: `python serial_reader.py --port COM3`.
2. Unplug the Arduino's USB cable from the computer.
3. Verify that `serial_reader.py` outputs a connection lost error message and starts trying to reconnect:
   `[Serial Error] Disconnected or error during reading...`
   `[Serial] Attempting to reconnect in 5 seconds...`
4. Plug the USB cable back in.
5. Verify that the script automatically picks up the port, logs `[Serial] Reconnected successfully!`, and resumes reading events.
