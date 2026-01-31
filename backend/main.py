import cv2
import time
import numpy as np
import hand_detector as hd
import pyautogui
import platform
import os
import math
import asyncio
import websockets
import threading
import json

################################
# Settings
################################
wCam, hCam = 640, 480
frameR = 100 # Frame Reduction
smoothening = 5
ws_port = 8765

# Optimize PyAutoGUI
pyautogui.PAUSE = 0 
pyautogui.FAILSAFE = False
################################

# Global State for WebSocket
current_state = {
    "mode": "Initializing",
    "fps": 0,
    "hand_detected": False,
    "gesture": "None"
}

def set_volume_windows(vol_level):
    """Set Windows system volume (0-100)."""
    try:
        vol = int(vol_level)
        os.system(f"nircmd.exe setsysvolume {int(vol * 655.35)}")  # requires NirCmd utility
    except Exception as e:
        print(f"Error setting volume: {e}")

async def ws_handler(websocket):
    while True:
        try:
            await websocket.send(json.dumps(current_state))
            await asyncio.sleep(0.1)
        except websockets.ConnectionClosed:
            break

async def start_server():
    async with websockets.serve(ws_handler, "localhost", ws_port):
        await asyncio.Future()  # run forever

def run_ws_server():
    asyncio.run(start_server())

def map_range(x, in_min, in_max, out_min, out_max):
    return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min

def main():
    # Start WebSocket Server
    t = threading.Thread(target=run_ws_server, daemon=True)
    t.start()
    print(f"WebSocket Server started on port {ws_port}")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera.")
        return

    cap.set(3, wCam)
    cap.set(4, hCam)
    
    pTime = 0
    detector = hd.HandDetector(max_hands=1)
    wScr, hScr = pyautogui.size()
    
    plocX, plocY = 0, 0
    clocX, clocY = 0, 0

    mode = "Cursor" 
    system_active = False
    toggle_start_time = 0
    swipe_start_x = -1
    
    prev_scroll_y = None  # for smooth scroll
    
    print("Gesture Controller Started.")

    while True:
        success, img = cap.read()
        if not success:
            break
            
        img = detector.find_hands(img)
        lmList, bbox = detector.find_position(img)
        
        current_state["hand_detected"] = len(lmList) > 0
        
        if len(lmList) != 0:
            x1, y1 = lmList[8][1:]   # Index Tip
            x2, y2 = lmList[12][1:]  # Middle Tip
            
            fingers = detector.fingers_up()
            
            cv2.rectangle(img, (frameR, frameR), (wCam - frameR, hCam - frameR), (255, 0, 255), 2)
            
            # -------------------- WAKE / SLEEP --------------------
            if fingers[1] == 0 and fingers[2] == 1 and fingers[3] == 0 and fingers[4] == 0:
                if toggle_start_time == 0:
                    toggle_start_time = time.time()
                elapsed = time.time() - toggle_start_time
                cv2.putText(img, f"Hold for Toggle: {int((1.0 - elapsed)*10)}", (wCam//2 - 100, hCam//2), cv2.FONT_HERSHEY_PLAIN, 3, (0, 0, 255), 3)
                if elapsed > 1.0:
                    system_active = not system_active
                    toggle_start_time = 0
                    color = (0, 255, 0) if system_active else (0, 0, 255)
                    cv2.circle(img, (wCam//2, hCam//2), 100, color, cv2.FILLED)
                    mode = "Active" if system_active else "Sleep"
                    current_state["mode"] = mode
                    time.sleep(1.0)
            else:
                toggle_start_time = 0

            if not system_active:
                cv2.rectangle(img, (0,0), (wCam, hCam), (0, 0, 255), 10)
                current_state["mode"] = "Sleep"
                current_state["gesture"] = "None"
            else:
                # -------------------- 4-FINGER SWIPE --------------------
                if fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 1 and fingers[4] == 1:
                    mode = "Swipe"
                    current_x = lmList[9][1]
                    if swipe_start_x == -1:
                        swipe_start_x = current_x
                    dx = current_x - swipe_start_x
                    if abs(dx) > 100:
                        if dx > 0:
                            pyautogui.hotkey('ctrl', 'right')
                            current_state["gesture"] = "Space Next"
                            cv2.putText(img, "NEXT SPACE", (wCam//2 - 100, hCam//2), cv2.FONT_HERSHEY_PLAIN, 4, (0, 255, 0), 4)
                        else:
                            pyautogui.hotkey('ctrl', 'left')
                            current_state["gesture"] = "Space Prev"
                            cv2.putText(img, "PREV SPACE", (wCam//2 - 100, hCam//2), cv2.FONT_HERSHEY_PLAIN, 4, (0, 255, 0), 4)
                        swipe_start_x = -1
                        time.sleep(0.5)
                
                # -------------------- SCROLL MODE --------------------
                elif fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 0:
                    mode = "Scroll"
                    current_state["gesture"] = "Scroll"
                    
                    mid_y = hCam // 2
                    deadzone = 50
                    
                    # Compute scroll distance proportional to hand
                    diff = y1 - mid_y
                    if abs(diff) > deadzone:
                        scroll_speed = int((abs(diff) - deadzone) * 1.2)  # tweak 1.2 for speed
                        if diff > 0:
                            pyautogui.scroll(-scroll_speed)
                            cv2.putText(img, f"SCROLL DOWN {scroll_speed}", (20, 100), cv2.FONT_HERSHEY_PLAIN, 2, (0, 255, 0), 2)
                        else:
                            pyautogui.scroll(scroll_speed)
                            cv2.putText(img, f"SCROLL UP {scroll_speed}", (20, 100), cv2.FONT_HERSHEY_PLAIN, 2, (0, 255, 0), 2)
                    
                # -------------------- VOLUME --------------------
                elif fingers[4] == 1 and fingers[1] == 0 and fingers[2] == 0:
                    mode = "Volume"
                    current_state["gesture"] = "Volume"
                    vol = np.interp(lmList[20][2], [frameR, hCam-frameR], [100, 0])
                    set_volume_windows(int(vol))
                    cv2.rectangle(img, (50, 150), (85, 400), (0, 255, 0), 3)
                    cv2.rectangle(img, (50, int(np.interp(vol, [0, 100], [400, 150]))), (85, 400), (0, 255, 0), cv2.FILLED)
                    cv2.putText(img, f"{int(vol)}%", (40, 450), cv2.FONT_HERSHEY_PLAIN, 2, (0, 255, 0), 2)
                
                # -------------------- CURSOR & CLICK --------------------
                elif fingers[1] == 1 and fingers[2] == 0:
                    mode = "Cursor"
                    x3 = np.interp(x1, (frameR, wCam - frameR), (wScr, 0))
                    y3 = np.interp(y1, (frameR, hCam - frameR), (0, hScr))
                    dist = math.hypot(x3 - plocX, y3 - plocY)
                    adaptive_smooth = 5
                    clocX = plocX + (x3 - plocX) / adaptive_smooth
                    clocY = plocY + (y3 - plocY) / adaptive_smooth
                    pyautogui.moveTo(clocX, clocY)
                    plocX, plocY = clocX, clocY

                    dist_click, img, _ = detector.find_distance(4, 8, img)
                    dist_dbl, img, lineInfoDbl = detector.find_distance(4, 12, img)
                    
                    if dist_dbl < 40:
                        cv2.circle(img, (lineInfoDbl[4], lineInfoDbl[5]), 15, (255, 0, 0), cv2.FILLED)
                        pyautogui.doubleClick()
                        current_state["gesture"] = "Double Click"
                        time.sleep(0.3)
                    elif dist_click < 40:
                        cx, cy = (lmList[4][1] + lmList[8][1]) // 2, (lmList[4][2] + lmList[8][2]) // 2
                        cv2.circle(img, (cx, cy), 15, (0, 255, 0), cv2.FILLED)
                        pyautogui.click()
                        current_state["gesture"] = "Click"
                    else:
                        current_state["gesture"] = "Move"

                # -------------------- RIGHT CLICK --------------------
                elif fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 1:
                    mode = "Right Click"
                    pyautogui.rightClick()
                    current_state["gesture"] = "Right Click"
                    time.sleep(0.3)
                
                else:
                    mode = "Idle"
                    current_state["gesture"] = "Idle"

        current_state["mode"] = mode
        if mode != "Swipe":
            swipe_start_x = -1

        cv2.putText(img, f"Mode: {mode}", (10, 50), cv2.FONT_HERSHEY_PLAIN, 2, (0,0,255), 3)

        cTime = time.time()
        fps = 1 / (cTime - pTime) if (cTime - pTime) > 0 else 0
        pTime = cTime
        current_state["fps"] = int(fps)
        cv2.putText(img, f"FPS: {int(fps)}", (400, 50), cv2.FONT_HERSHEY_PLAIN, 2, (255, 0, 0), 3)
        
        cv2.imshow("Gesture Controller", img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
