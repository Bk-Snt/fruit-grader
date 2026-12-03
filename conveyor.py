# conveyor.py - Day 3: Pygame conveyor, camera trigger and Modbus link to the PLC
# The PLC owns the belt position; this script only draws, grades and reports.
import random
from pathlib import Path

import numpy as np
import pygame
from pymodbus.client import ModbusTcpClient

from config import (PLC_IP, PLC_PORT, HR_FRUIT_SEQ, IR_BELT_POS, IR_DIVERTERS,
                    IR_ACK_SEQ, IR_STATUS, IR_COUNTS, IR_BLOCK_LEN, CAMERA_X, OUTLET_X)
from grader import measure, grade

W, H = 1000, 460
BELT_Y, BELT_H = 170, 130          # belt centre line and height (px)
START_X = -60                      # apples appear off-screen to the left
GAP_MM = (160, 260)                # random spacing between apples
NAMES = {1: "Premium", 2: "Standard", 3: "Reject"}
COLOURS = {1: (60, 180, 75), 2: (240, 170, 40), 3: (220, 60, 60)}


def wrap(d):
    return d & 0xFFFF              # belt position is a 16-bit counter


class Apple:
    def __init__(self, image, spawn_pos):
        self.image = image
        self.spawn = spawn_pos     # belt position when this apple appeared
        self.grade = None
        self.lane = None           # set when a diverter pushes it
        self.x, self.y = START_X, BELT_Y

    def update(self, belt):
        if self.lane is None:
            self.x = START_X + wrap(belt - self.spawn)
        else:
            self.y += 6            # falling into the chute

    def camera_pos(self):
        """Belt position at the moment this apple's centre was under the camera."""
        return wrap(self.spawn + CAMERA_X - START_X)


def load_sprites():
    files = sorted(Path("images/sprites").glob("*.png"))
    if not files:
        raise SystemExit("No sprites found - run prepare_images.py first")
    return [pygame.image.load(str(f)).convert_alpha() for f in files]


def random_apple(sprites, belt):
    img = random.choice(sprites)
    size = random.randint(60, 100)                 # simulated fruit size
    scale = size / 100                             # sprites: apple body = 100 px
    img = pygame.transform.smoothscale(
        img, (round(img.get_width() * scale), round(img.get_height() * scale)))
    return Apple(img, belt)


def draw_scene(screen, belt, diverters):
    screen.fill((235, 235, 235))
    top = BELT_Y - BELT_H // 2
    pygame.draw.rect(screen, (60, 60, 60), (0, top, W, BELT_H))
    for x in range(-40, W + 40, 40):                # moving belt slats
        sx = x + belt % 40
        pygame.draw.line(screen, (75, 75, 75), (sx, top), (sx, top + BELT_H), 2)
    for lane, ox in OUTLET_X.items():
        pygame.draw.rect(screen, (200, 200, 200), (ox - 45, top + BELT_H, 90, H - top - BELT_H))
        label = FONT.render(NAMES[lane], True, COLOURS[lane])
        screen.blit(label, (ox - label.get_width() // 2, H - 28))
        on = diverters & (1 << (lane - 1))
        paddle_y = top + 10 if on else top - 28    # paddle pushes down across the belt
        pygame.draw.rect(screen, COLOURS[lane] if on else (120, 120, 120),
                         (ox - 40, paddle_y, 80, 18), border_radius=4)


def draw_hud(screen, text_lines):
    for i, line in enumerate(text_lines):
        screen.blit(FONT.render(line, True, (20, 20, 20)), (10, 8 + i * 22))


pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Fruit Grader Demo")
FONT = pygame.font.SysFont("arial", 18)
clock = pygame.time.Clock()
sprites = load_sprites()

client = ModbusTcpClient(PLC_IP, port=PLC_PORT, timeout=1)
apples, seq, prev_div = [], None, 0
next_gap, last_spawn = random.randint(*GAP_MM), None
last_result, sent_at = "", 0
stats = {"graded": 0, "correct": 0, "wrong": 0, "missed": 0}

try:
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                raise KeyboardInterrupt

        # 1. Read the PLC
        try:
            if not client.connected:
                client.connect()
            r = client.read_input_registers(IR_BELT_POS, count=IR_BLOCK_LEN)
            regs = None if r.isError() else r.registers
        except Exception:
            regs = None
        if regs is None:
            screen.fill((235, 235, 235))
            draw_hud(screen, [f"PLC offline - cannot reach {PLC_IP}:{PLC_PORT}, retrying..."])
            pygame.display.flip()
            clock.tick(5)
            continue

        belt, diverters, ack = regs[IR_BELT_POS], regs[IR_DIVERTERS], regs[IR_ACK_SEQ]
        running, fault = regs[IR_STATUS] & 1, regs[IR_STATUS] & 2
        counts = regs[IR_COUNTS:IR_COUNTS + 3]
        if seq is None:
            seq = ack                                  # carry on from the PLC's last value

        # 2. Spawn apples while the belt runs
        if running and (last_spawn is None or wrap(belt - last_spawn) >= next_gap):
            apples.append(random_apple(sprites, belt))
            last_spawn, next_gap = belt, random.randint(*GAP_MM)

        # 3. Move apples; react to diverter rising edges
        for a in apples:
            a.update(belt)
        rising = diverters & ~prev_div
        prev_div = diverters
        for lane, ox in OUTLET_X.items():
            if rising & (1 << (lane - 1)):
                near = [a for a in apples if a.lane is None and abs(a.x - ox) < 50]
                if near:
                    a = min(near, key=lambda a: abs(a.x - ox))
                    a.lane = lane
                    stats["correct" if a.grade == lane else "wrong"] += 1

        # 4. Draw belt and apples
        draw_scene(screen, belt, diverters)
        for a in apples:
            screen.blit(a.image, a.image.get_rect(center=(round(a.x), round(a.y))))

        # 5. Camera: grade each apple once as it reaches the camera
        cam = pygame.Rect(CAMERA_X - 60, BELT_Y - 60, 120, 120)
        for a in apples:
            if a.grade is None and a.lane is None and a.x >= CAMERA_X:
                crop = pygame.surfarray.array3d(screen.subsurface(cam)).swapaxes(0, 1)
                m = measure(np.ascontiguousarray(crop))
                a.grade = grade(m)
                seq = seq % 65535 + 1
                client.write_registers(HR_FRUIT_SEQ, [seq, a.grade, a.camera_pos()])
                sent_at = pygame.time.get_ticks()
                stats["graded"] += 1
                if m:
                    last_result = (f"Last: {NAMES[a.grade]}  area {m['area']:.0f}  "
                                   f"red {m['red']:.2f}  defect {m['defect']:.2f}")
        pygame.draw.rect(screen, (0, 120, 255), cam, 2)
        screen.blit(FONT.render("camera", True, (0, 120, 255)), (cam.x, cam.bottom + 2))

        # 6. Labels, missed apples, HUD
        for a in apples:
            if a.grade and a.lane is None:
                tag = FONT.render(NAMES[a.grade], True, COLOURS[a.grade])
                screen.blit(tag, (a.x - tag.get_width() // 2, BELT_Y + BELT_H // 2 + 4))
        for a in [a for a in apples if a.x > W + 60]:
            stats["missed"] += 1
        apples = [a for a in apples if a.x <= W + 60 and a.y <= H + 60]

        state = "FAULT" if fault else ("RUNNING" if running else "STOPPED")
        warn = "  PLC NOT ACKING" if ack != seq and pygame.time.get_ticks() - sent_at > 1000 else ""
        draw_hud(screen, [
            f"PLC {state}  belt {belt} mm  |  Premium {counts[0]}  Standard {counts[1]}  "
            f"Reject {counts[2]}  |  wrong lane {stats['wrong']}  missed {stats['missed']}{warn}",
            last_result,
        ])
        pygame.display.flip()
        clock.tick(60)
except KeyboardInterrupt:
    pass
finally:
    print("Session:", stats)
    client.close()
    pygame.quit()
