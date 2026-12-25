import math
import time

import cv2
import mediapipe as mp
import numpy as np
import pyautogui

pyautogui.PAUSE = 0  # fail-safe stays on: move the real mouse to a screen corner to stop

PINCH = 25          # pixel distance that counts as a pinch
DRAG_AFTER = 0.6    # hold a pinch this long to drag
DOUBLE_CLICK = 0.8  # max seconds between two left pinches
BUTTONS = ("left", "right", "middle")  # thumb + index, middle, ring
POSES = {                              # fingers up: index, middle, ring, little
    (True, True, False, False): "scroll",
    (True, True, True, False): "back/forward",
    (True, True, True, True): "zoom",
    (False, False, False, True): "pause",
}
SPEED_DISTANCE = 150  # lower = faster cursor
MARGIN = 0.25       # higher = less hand movement needed


GUIDE = (  # (label prefix, text shown in the window)
    ("move", "Move hand: move cursor"),
    ("left", "Thumb+index: click / twice / hold to drag"),
    ("right", "Thumb+middle: right click"),
    ("middle", "Thumb+ring: middle click"),
    ("scroll", "2 fingers up: scroll"),
    ("back", "3 fingers swipe: back / forward"),
    ("zoom", "4 fingers up: zoom"),
    ("pause", "Little finger only: pause"),
)


def show(img, label, fps):
    """Camera view on the left, gesture guide on the right."""
    panel = np.zeros((480, 420, 3), np.uint8)
    cv2.putText(panel, f"Now: {label}   FPS: {fps}", (10, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    for i, (key, text) in enumerate(GUIDE):
        y = 90 + i * 45
        if label.startswith(key):
            cv2.rectangle(panel, (4, y - 26), (416, y + 12), (0, 110, 0), -1)
        cv2.putText(panel, text, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.imshow("Virtual Mouse", np.hstack((cv2.resize(img, (640, 480)), panel)))
    cv2.setWindowProperty("Virtual Mouse", cv2.WND_PROP_TOPMOST, 1)  # stay visible


def to_screen(value, size):
    scaled = (value - MARGIN) / (1 - 2 * MARGIN)
    return min(max(scaled * size, 1), size - 2)


def main():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # DirectShow camera driver (Windows)
    cv2.namedWindow("Virtual Mouse", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Virtual Mouse", 800, 362)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
    screen_w, screen_h = pyautogui.size()
    hands = mp.solutions.hands.Hands(max_num_hands=1, model_complexity=0)

    prev_x, prev_y = pyautogui.position()
    button, pinch_start, dragging = None, 0, False
    pose, anchor, swiped = None, None, False
    last_click, last_pos = 0, (0, 0)
    last_time = time.time()

    try:
        while True:
            ok, img = cap.read()
            if not ok:
                break
            img = cv2.flip(img, 1)
            h, w, _ = img.shape
            results = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            now = time.time()
            label = "No hand"

            if results.multi_hand_landmarks:
                lm = [(p.x * w, p.y * h) for p in results.multi_hand_landmarks[0].landmark]
                up = tuple(lm[tip][1] < lm[tip - 2][1] for tip in (8, 12, 16, 20))
                gaps = [math.dist(lm[4], lm[tip]) for tip in (8, 12, 16)]
                nearest = gaps.index(min(gaps))
                pinched = BUTTONS[nearest] if gaps[nearest] < PINCH else None
                current = None if pinched or button else POSES.get(up)
                mp.solutions.drawing_utils.draw_landmarks(
                    img, results.multi_hand_landmarks[0], mp.solutions.hands.HAND_CONNECTIONS)
                # Yellow dot: the point that steers the cursor
                cv2.circle(img, (int(lm[5][0]), int(lm[5][1])), 7, (0, 255, 255), -1)
                label = current or "move"

                if current != pose:
                    pose, anchor, swiped = current, lm[5], False

                if pinched and not button:
                    button, pinch_start = pinched, now

                if button and pinched == button:
                    # Held pinch: drag with that button
                    if not dragging and now - pinch_start > DRAG_AFTER:
                        pyautogui.mouseDown(button=button)
                        dragging = True
                    label = button + (" drag" if dragging else " pinch")
                elif button:
                    # Released: finish the drag, or click
                    if dragging:
                        pyautogui.mouseUp(button=button)
                    elif button == "left" and now - last_click < DOUBLE_CLICK:
                        pyautogui.click(*last_pos)  # second click: double-click
                        last_click = 0
                    else:
                        pyautogui.click(button=button)
                        if button == "left":
                            last_click, last_pos = now, pyautogui.position()
                    button, dragging = None, False

                # The knuckle steers the cursor, so it stays steady while pinching
                if current is None and (not button or dragging):
                    tx = to_screen(lm[5][0] / w, screen_w)
                    ty = to_screen(lm[5][1] / h, screen_h)
                    # Big moves follow at once; small ones are smoothed to stop shaking
                    gain = min(1, max(0.35, math.dist((tx, ty), (prev_x, prev_y)) / SPEED_DISTANCE))
                    x = prev_x + (tx - prev_x) * gain
                    y = prev_y + (ty - prev_y) * gain
                    pyautogui.moveTo(x, y)
                    prev_x, prev_y = x, y
                elif current in ("scroll", "zoom", "back/forward"):
                    dx, dy = lm[5][0] - anchor[0], lm[5][1] - anchor[1]
                    if current == "back/forward":
                        if not swiped and abs(dx) > 60:
                            pyautogui.hotkey("alt", "right" if dx > 0 else "left")
                            swiped = True
                    elif current == "zoom" and abs(dy) > 15:
                        with pyautogui.hold("ctrl"):
                            pyautogui.scroll(-120 if dy > 0 else 120)
                        anchor = lm[5]
                    elif current == "scroll" and max(abs(dx), abs(dy)) > 4:
                        if abs(dy) >= abs(dx):
                            pyautogui.scroll(int(-dy * 10))
                        else:
                            with pyautogui.hold("shift"):  # sideways scroll
                                pyautogui.scroll(int(-dx * 10))
                        anchor = lm[5]
            else:
                if dragging:
                    pyautogui.mouseUp(button=button)
                button, dragging, pose = None, False, None

            fps = 1 / max(now - last_time, 0.0001)
            last_time = now
            # Box: move the yellow dot inside it to reach the whole screen
            cv2.rectangle(img, (int(w * MARGIN), int(h * MARGIN)),
                          (int(w * (1 - MARGIN)), int(h * (1 - MARGIN))), (255, 0, 255), 1)
            show(img, label, int(fps))
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        if dragging:
            pyautogui.mouseUp(button=button)
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
