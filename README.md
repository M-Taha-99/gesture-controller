Gesture Controller (Hand Gesture Mouse & Controls)
===============================================

Overview
--------
A lightweight hand-gesture controller that uses a webcam to control the system cursor and perform common actions (click, double-click, right-click, scroll, slide between slides, and system volume) using hand poses. It runs a small WebSocket server that publishes telemetry (mode, FPS, gesture, hand detection state) for external UIs.

This repository contains the backend gesture logic implemented in `backend/main.py` (OpenCV + a `hand_detector` helper module, plus `pyautogui` for OS interactions and `websockets` for the telemetry server).

Features
--------
- Cursor control and click/double-click using index-finger gestures
- Smooth scrolling using a two-finger gesture
- Volume control (Windows via NirCmd helper) using pinky gesture
- 4-finger swipe to trigger next/previous (Ctrl+Right / Ctrl+Left)
- Right-click gesture
- Wake/Sleep toggle via a hold gesture
- Runs a WebSocket server publishing current state to clients (port 8765 by default)

Requirements
------------
- Python 3.8+
- A working webcam
- Windows (recommended) for full functionality (volume control uses NirCmd on Windows)

Python dependencies (install via pip):

- opencv-python
- numpy
- pyautogui
- websockets

Example install command:

```bash
pip install opencv-python numpy pyautogui websockets
```

Note: `hand_detector.py` is expected to be present in the same folder (or importable). It likely wraps MediaPipe or a custom detection routine.

Optional external tools
----------------------
- NirCmd (Windows) - required if you want the script to change system volume via the `set_volume_windows` helper. Download from: https://www.nirsoft.net/utils/nircmd.html and make sure `nircmd.exe` is on PATH or in the same directory as the script.

Usage
-----
1. Open a terminal in the project root (gesture-controller).
2. Run the backend gesture controller:

```bash
python backend/main.py
```

3. The script will open a window showing the camera feed and overlayed state. Press `q` to quit.
4. A WebSocket server will run on `ws://localhost:8765` and stream JSON state updates (mode, fps, hand_detected, gesture).

Notes about gestures
--------------------
- Wake/Sleep: Hold the specific single-finger pattern shown in the video feed for ~1s to toggle active/sleep mode.
- Cursor: Index finger up — move the mouse.
- Click / Double-Click: Pinch or move thumb+index close together.
- Scroll: Index + middle finger up — move hand up/down to scroll.
- Volume: Pinky-only gesture adjusts volume (on Windows via NirCmd).
- Swipe: 4 fingers up and quick horizontal movement triggers slide change (Ctrl+Right / Ctrl+Left).

WebSocket API
-------------
The server broadcasts the `current_state` JSON object approximately every 0.1s. Example object:

```json
{
  "mode": "Cursor",
  "fps": 24,
  "hand_detected": true,
  "gesture": "Click"
}
```

Connect to `ws://localhost:8765` with any WebSocket client to receive updates.

Troubleshooting
---------------
- Camera not found: ensure your webcam is available and not used by another app.
- PyAutoGUI not moving the cursor: On some platforms, GUI automation requires accessibility permissions or running the script with proper privileges.
- Volume control not working on Windows: install `nircmd.exe` and ensure it is accessible from PATH or present next to `main.py`.
- High CPU usage: lower camera resolution or tweak smoothing and processing frequency.

Security & Privacy
------------------
- This project accesses the webcam and controls the mouse. Use it locally and only with trusted code.
- WebSocket server listens on localhost by default. Do not expose the port to untrusted networks without adding authentication.

Development / Contributing
--------------------------
- The gesture logic is in `backend/main.py`. If you want to add gestures, modify the detection logic and update the `current_state` payload accordingly.
- If you implement a front-end UI, it can connect to the WebSocket server on port 8765 to show live telemetry.

License
-------
Add your preferred license information here (MIT, Apache-2.0, etc.).

Credits
-------
Built with OpenCV, PyAutoGUI, and a hand detection helper module.

--
Generated README for the gesture-controller backend. Adjust paths, license, or dependency versions as needed.
