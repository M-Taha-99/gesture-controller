import cv2
import numpy as np
import time
import os
import mediapipe as mp

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class HandDetector:
    def __init__(self, max_hands=1, detection_con=0.5, track_con=0.5):
        self.max_hands = max_hands

        # Absolute path to model
        model_path = os.path.join(
            os.path.dirname(__file__),
            "hand_landmarker.task"
        )

        base_options = python.BaseOptions(model_asset_path=model_path)

        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=self.max_hands,
            min_hand_detection_confidence=detection_con,
            min_hand_presence_confidence=detection_con,
            min_tracking_confidence=track_con
        )

        self.landmarker = vision.HandLandmarker.create_from_options(options)

        self.results = None
        self.lm_list = []
        self.tip_ids = [4, 8, 12, 16, 20]

    # -------------------------------------------------
    # Detect hands and draw landmarks
    # -------------------------------------------------
    def find_hands(self, img, draw=True):
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=img_rgb
        )

        timestamp_ms = int(time.time() * 1000)
        self.results = self.landmarker.detect_for_video(
            mp_image, timestamp_ms
        )

        if not self.results.hand_landmarks:
            return img

        h, w, _ = img.shape

        for hand_landmarks in self.results.hand_landmarks:
            points = []

            # Collect points
            for lm in hand_landmarks:
                px, py = int(lm.x * w), int(lm.y * h)
                points.append([px, py])

                if draw:
                    cv2.circle(
                        img, (px, py),
                        5, (255, 0, 255), cv2.FILLED
                    )

            # Draw connections
            if draw:
                points = np.array(points, np.int32)

                fingers = [
                    [0, 1, 2, 3, 4],        # Thumb
                    [0, 5, 6, 7, 8],        # Index
                    [5, 9, 10, 11, 12],     # Middle
                    [9, 13, 14, 15, 16],    # Ring
                    [13, 17, 18, 19, 20],   # Pinky
                    [0, 17]                 # Palm base
                ]

                for finger in fingers:
                    cv2.polylines(
                        img,
                        [points[finger]],
                        False,
                        (255, 255, 255),
                        2
                    )

        return img

    # -------------------------------------------------
    # Get landmark positions + bounding box
    # -------------------------------------------------
    def find_position(self, img, hand_no=0, draw=True):
        self.lm_list = []
        x_list, y_list = [], []
        bbox = []

        if self.results and self.results.hand_landmarks:
            if hand_no < len(self.results.hand_landmarks):
                hand = self.results.hand_landmarks[hand_no]
                h, w, _ = img.shape

                for idx, lm in enumerate(hand):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    self.lm_list.append([idx, cx, cy])
                    x_list.append(cx)
                    y_list.append(cy)

                if x_list:
                    xmin, xmax = min(x_list), max(x_list)
                    ymin, ymax = min(y_list), max(y_list)
                    bbox = [xmin, ymin, xmax, ymax]

                    if draw:
                        cv2.rectangle(
                            img,
                            (xmin - 20, ymin - 20),
                            (xmax + 20, ymax + 20),
                            (0, 255, 0),
                            2
                        )

        return self.lm_list, bbox

    # -------------------------------------------------
    # Fingers up detection
    # -------------------------------------------------
    def fingers_up(self):
        if len(self.lm_list) == 0:
            return []

        fingers = []

        # Thumb (right hand assumption)
        if self.lm_list[self.tip_ids[0]][1] < self.lm_list[self.tip_ids[0] - 1][1]:
            fingers.append(1)
        else:
            fingers.append(0)

        # Other 4 fingers
        for i in range(1, 5):
            if self.lm_list[self.tip_ids[i]][2] < self.lm_list[self.tip_ids[i] - 2][2]:
                fingers.append(1)
            else:
                fingers.append(0)

        return fingers

    # -------------------------------------------------
    # Distance between two landmarks
    # -------------------------------------------------
    def find_distance(self, p1, p2, img, draw=True, r=15, t=3):
        x1, y1 = self.lm_list[p1][1:]
        x2, y2 = self.lm_list[p2][1:]

        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

        if draw:
            cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), t)
            cv2.circle(img, (x1, y1), r, (255, 0, 255), cv2.FILLED)
            cv2.circle(img, (x2, y2), r, (255, 0, 255), cv2.FILLED)
            cv2.circle(img, (cx, cy), r, (0, 0, 255), cv2.FILLED)

        length = np.hypot(x2 - x1, y2 - y1)
        return length, img, [x1, y1, x2, y2, cx, cy]
