# Virtual Mouse Using Hand Gestures
Control the mouse with one hand through a webcam. Built with Python, OpenCV, MediaPipe and PyAutoGUI.

| Gesture | Mouse action |
|---|---|
| Move hand | Move cursor / hover |
| Thumb + index pinch | Left click |
| Pinch index twice quickly | Double-click |
| Hold thumb + index | Drag and drop, select text |
| Thumb + middle pinch (hold) | Right click (right drag) |
| Thumb + ring pinch (hold) | Middle click (middle drag) |
| Index + middle up, move | Scroll up, down, sideways |
| Index + middle + ring up, swipe | Back / forward |
| All four fingers up, move up or down | Zoom |
| Only little finger up | Pause (like lifting the mouse) |

## Run
    py -3.11 -m venv venv
    .\venv\Scripts\python.exe -m pip install -r requirements.txt
    .\venv\Scripts\python.exe main.py

Press `q` in the camera window to quit.
