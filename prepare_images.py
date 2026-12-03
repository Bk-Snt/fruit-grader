# prepare_images.py - Day 2: cut apples out of their (plain, light) background
# Put photos in images/raw, run:  python prepare_images.py
# Writes transparent PNG sprites to images/sprites. Check them by eye afterwards.
from pathlib import Path
import cv2
import numpy as np

RAW = Path("images/raw")
OUT = Path("images/sprites")
OUT.mkdir(parents=True, exist_ok=True)

for path in sorted(RAW.glob("*")):
    if path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        continue
    img = cv2.imread(str(path))
    if img is None:
        continue
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # background = pale, low-saturation pixels; the apple is everything else
    background = (hsv[:, :, 1] < 40) & (hsv[:, :, 2] > 170)
    mask = np.where(background, 0, 255).astype(np.uint8)
    kernel = np.ones((7, 7), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        print("skip (no apple found):", path.name)
        continue
    apple = max(contours, key=cv2.contourArea)
    filled = np.zeros_like(mask)
    cv2.drawContours(filled, [apple], -1, 255, cv2.FILLED)

    x, y, w, h = cv2.boundingRect(apple)
    rgba = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = filled
    crop = rgba[y:y + h, x:x + w]
    # Size by the apple's body, not its stem or leaf: a wide opening removes thin parts
    k = int(0.25 * max(w, h)) | 1
    body = cv2.morphologyEx(filled, cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    body_contours, _ = cv2.findContours(body, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    bw, bh = (cv2.boundingRect(max(body_contours, key=cv2.contourArea))[2:]
              if body_contours else (w, h))
    scale = 100 / max(bw, bh)                     # apple body = 100 px across
    crop = cv2.resize(crop, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT / (path.stem + ".png")), crop)
    print("ok:", path.name)
