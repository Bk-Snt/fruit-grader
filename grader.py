# grader.py - Day 2: measure colour, size and defects, then grade
import cv2
import numpy as np

# Tune these on Day 2 by printing measure() for good and bad apples
MIN_AREA = 3500          # px^2, smaller = undersize reject
PREMIUM_AREA = 4700      # px^2
PREMIUM_RED = 0.75       # share of the apple that is red
MAX_DEFECT = 0.08        # share of the apple that is dark/brown
PREMIUM_MAX_BLEMISH = 0.06   # Premium must be nearly spotless

# Rot checks - any one of these makes the apple a Reject (tuned on the 30 Day 2 photos)
MAX_BLEMISH = 0.15       # bruises, brown patches, dark marks
MAX_DULL_BROWN = 0.15    # rotten flesh: brownish-orange, low saturation, darker
MAX_TEXTURE = 7.5        # wrinkled, shrivelled skin (fine detail inside the apple)
MAX_ORANGE = 0.60        # skin turned orange-brown all over


def measure(rgb):
    """rgb: HxWx3 uint8 image of one apple on the dark grey belt."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    # The belt is grey (saturation ~0), so anything saturated is fruit
    mask = np.where(s > 60, 255, 0).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    apple = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(apple)
    filled = np.zeros_like(mask)
    cv2.drawContours(filled, [apple], -1, 255, cv2.FILLED)
    inside = filled > 0
    n = max(int(inside.sum()), 1)

    red = ((h <= 10) | (h >= 160)) & (s > 90) & (v > 70)
    defect = (v < 60) | ((h >= 8) & (h <= 25) & (v < 120))

    # Blemishes: brown patches, or small marks darker than the skin around them
    # (black-hat filter). The rim is left out because an apple's edge is naturally darker.
    inner = cv2.erode(filled, np.ones((7, 7), np.uint8)) > 0
    ni = max(int(inner.sum()), 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    spots = cv2.morphologyEx(np.ascontiguousarray(v), cv2.MORPH_BLACKHAT, kernel) > 45
    brown = (h >= 8) & (h <= 30) & (s > 40) & (v < 170)
    dull_brown = (h >= 5) & (h <= 25) & (s < 150) & (v < 200)
    orange = (h >= 9) & (h <= 18)

    # Texture: how much fine detail is left after a slight blur (wrinkles score high)
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    detail = np.abs(grey - cv2.GaussianBlur(grey, (0, 0), 2))

    return {
        "area": area,
        "red": float((red & inside).sum()) / n,
        "defect": float((defect & inside).sum()) / n,
        "blemish": float(((brown | spots) & inner).sum()) / ni,
        "dull_brown": float((dull_brown & inner).sum()) / ni,
        "orange": float((orange & inner).sum()) / ni,
        "texture": float(detail[inner].mean()),
    }


def is_rotten(m):
    return (m["defect"] > MAX_DEFECT or m["blemish"] > MAX_BLEMISH
            or m["dull_brown"] > MAX_DULL_BROWN or m["texture"] > MAX_TEXTURE
            or m["orange"] > MAX_ORANGE)


def grade(m):
    """1 = Premium, 2 = Standard, 3 = Reject."""
    if m is None or m["area"] < MIN_AREA or is_rotten(m):
        return 3
    if (m["red"] >= PREMIUM_RED and m["area"] >= PREMIUM_AREA
            and m["blemish"] <= PREMIUM_MAX_BLEMISH):
        return 1
    return 2
