# python -m pip install -r requirements.txt

# External Imports
import cv2
import mediapipe as mp

import os
import time
from pathlib import Path
from collections import deque

# Internal Imports


# ---------------------------------------------------------------------------
# Define Filepaths
# ---------------------------------------------------------------------------

# Define Path To Model Folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_FOLDER = PROJECT_ROOT / "models"

# Define Path To Specific Models
MODEL_PATH_HAND = os.path.join(MODEL_FOLDER, "hand_landmarker.task")

# Check That Model File Is Present
if not Path(MODEL_PATH_HAND).exists():
    raise FileNotFoundError(
        f"MediaPipe model not found: {MODEL_PATH_HAND}\n"
        f"Download hand_landmarker.task and place it in {MODEL_FOLDER}."
    )


# ---------------------------------------------------------------------------
# Initialise Hand Tracking
# ---------------------------------------------------------------------------

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL_PATH_HAND)),
    running_mode=VisionRunningMode.VIDEO,
    num_hands=2,
    min_hand_detection_confidence=0.5,
    min_hand_presence_confidence=0.5,
    min_tracking_confidence=0.5
)

# --------------------------------------------------
# TRACKING CONFIGURATION
# --------------------------------------------------

trails = {
    0: deque(maxlen=50),
    1: deque(maxlen=50)
}



# --------------------------------------------------
# Define Gestures
# --------------------------------------------------

# Internal Imports
from commands import classify, GestureTrigger, debug_text

SHOW_DEBUG = True   # turn off when done tuning

triggers = {0: GestureTrigger(), 1: GestureTrigger()}











# --------------------------------------------------
# WEBCAM
# --------------------------------------------------

cap = cv2.VideoCapture(0)

start_time = time.time()

with HandLandmarker.create_from_options(options) as landmarker:

    while cap.isOpened():

        success, frame = cap.read()

        if not success:
            break

        # Mirror image
        frame = cv2.flip(frame, 1)

        height, width, _ = frame.shape

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(
            frame, cv2.COLOR_BGR2RGB
        )

        # MediaPipe requires timestamps in milliseconds
        timestamp = int(
            (time.time() - start_time) * 1000
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        results = landmarker.detect_for_video(
            mp_image,
            timestamp
        )

        # --------------------------------------------------
        # PROCESS DETECTED HANDS
        # --------------------------------------------------

        if results.hand_landmarks:

            detected = len(results.hand_landmarks) if results.hand_landmarks else 0
            for idx in range(detected, 2):
                triggers[idx].update(None)

            for hand_idx, hand_landmarks in enumerate(
                results.hand_landmarks
            ):

                # Convert normalised coordinates to pixels
                points = []

                for landmark in hand_landmarks:

                    x = int(landmark.x * width)
                    y = int(landmark.y * height)

                    points.append((x, y))

                    cv2.circle(
                        frame,
                        (x, y),
                        4,
                        (0, 255, 0),
                        -1
                    )

                # Draw hand connections
                connections = (
                    mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS
                )

                for connection in connections:

                    start = connection.start
                    end = connection.end

                    cv2.line(
                        frame,
                        points[start],
                        points[end],
                        (255, 0, 255),
                        2
                    )

                # Calculate hand centre
                cx = int(
                    sum(p[0] for p in points) / len(points)
                )

                cy = int(
                    sum(p[1] for p in points) / len(points)
                )

                # Store hand centre
                trails[hand_idx].append((cx, cy))

                cv2.circle(
                    frame,
                    (cx, cy),
                    8,
                    (0, 0, 255),
                    -1
                )

                # Display trajectory
                trail = list(trails[hand_idx])

                for i in range(1, len(trail)):

                    cv2.line(
                        frame,
                        trail[i - 1],
                        trail[i],
                        (255, 255, 0),
                        2
                    )

                cv2.putText(
                    frame,
                    f"Hand {hand_idx + 1}",
                    (cx + 10, cy - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 255),
                    2
                )

                # Classify gesture
                name = classify(points)
                triggers[hand_idx].update(name)

                if name:
                    cv2.putText(frame, name, (cx + 10, cy + 20),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                if SHOW_DEBUG:
                    for i, line in enumerate(debug_text(points)):
                        cv2.putText(frame, line, (10, 30 + 25 * i + 60 * hand_idx),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


                

        # --------------------------------------------------
        # DISPLAY
        # --------------------------------------------------

        cv2.imshow(
            "MediaPipe Hand Motion Tracking",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()

