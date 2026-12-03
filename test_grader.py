# test_grader.py - Day 2: print measurements for every sprite at three sizes
from pathlib import Path
import cv2
import numpy as np
from grader import measure, grade

for f in sorted(Path("images/sprites").glob("*.png")):
    sprite = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)          # BGRA
    for size in (60, 80, 100):                                 # same range as conveyor.py
        k = size / 100                                         # sprites: apple body = 100 px
        s = cv2.resize(sprite, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        h, w = s.shape[:2]
        frame = np.full((160, 160, 3), 60, np.uint8)           # grey belt
        y0, x0 = (160 - h) // 2, (160 - w) // 2
        alpha = s[:, :, 3:4] / 255.0
        roi = frame[y0:y0 + h, x0:x0 + w]
        frame[y0:y0 + h, x0:x0 + w] = (s[:, :, :3] * alpha + roi * (1 - alpha)).astype(np.uint8)
        frame = frame[20:140, 20:140]                           # same 120 px box as the camera
        m = measure(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        print(f"{f.name:20} {size:3}px  area {m['area']:6.0f}  red {m['red']:.2f}  "
              f"defect {m['defect']:.2f}  blemish {m['blemish']:.2f}  dull {m['dull_brown']:.2f}  "
              f"orange {m['orange']:.2f}  texture {m['texture']:.1f}  -> grade {grade(m)}")
