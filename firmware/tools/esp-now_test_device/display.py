"""
display.py
=========
Handling user feedback, through the OLED.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from config import OLED_W, OLED_H, i2c
import ssd1306
import gfx

# INITIALIZATION ########################
# OLED
oled     = ssd1306.SSD1306_I2C(OLED_W, OLED_H, i2c)
oled_gfx = gfx.GFX(OLED_W, OLED_H, oled.pixel, oled.hline, oled.vline)

# FUNCTIONS #############################
def show():
    """Same as oled.show(), but sent in 8 small pieces. A full screen blocks
    everything for about 25 ms, this lets the link run between pieces."""
    for cmd in (ssd1306.SET_COL_ADDR, 0, OLED_W - 1,
                ssd1306.SET_PAGE_ADDR, 0, oled.pages - 1):
        oled.write_cmd(cmd)
    buffer = memoryview(oled.buffer)
    for i in range(0, len(buffer), OLED_W):
        oled.write_data(buffer[i:i + OLED_W])

def draw_centered(text, center_x, y):
    width = len(text) * 8
    x = center_x - (width // 2)
    oled.text(text, x, y)

def draw_right_aligned(text, right_x, y):
    oled.text(text, right_x - len(text)*8, y)

import math
import link

def draw_inputs_screen():
    """Draw the remote's inputs, received over ESP-NOW: pots as 270-degree
    gauges, buttons as two diamonds of circles (filled = pressed), sticks as boxes with a moving dot.
    Reads the latest values from link.py. Does not clear or show the screen."""

    # Latest received values (raw 0 to 65535 -> usable ranges)
    axes = [(j - 32768) / 32768 for j in link.joy_vals]      # lx, ly, rx, ry: -1 to 1
    pots = [p / 65535 for p in link.pot_vals]                # 0 to 1
    btns = [link.btn_bits >> i & 1 == 1 for i in range(8)]    # True = pressed

    def gauge(cx, cy, r, value):
        # Arc from 135 deg (bottom-left) sweeping 270 deg to bottom-right
        start, sweep = 135, 270
        prev = None
        for deg in range(start, start + sweep + 1, 15):
            a = math.radians(deg)
            pt = (cx + round(r * math.cos(a)), cy + round(r * math.sin(a)))
            if prev:
                oled.line(prev[0], prev[1], pt[0], pt[1], 1)
            prev = pt
        # Needle
        a = math.radians(start + sweep * max(0.0, min(1.0, value)))
        oled.line(cx, cy,
                  cx + round((r - 3) * math.cos(a)),
                  cy + round((r - 3) * math.sin(a)), 1)
        oled_gfx.fill_circle(cx, cy, 1, 1)

    def diamond(cx, cy, states):
        # Order: top, right, bottom, left (clockwise from top)
        spots = ((0, -8), (8, 0), (0, 8), (-8, 0))
        for (dx, dy), pressed in zip(spots, states):
            if pressed:
                oled_gfx.fill_circle(cx + dx, cy + dy, 3, 1)
            else:
                oled_gfx.circle(cx + dx, cy + dy, 3, 1)

    def stick(x, y, size, sx, sy):
        oled.rect(x, y, size, size, 1)
        c = size // 2
        oled.pixel(x + c, y + c, 1)                      # Center mark
        travel = c - 3                                   # Keep the dot inside the box
        dx = x + c + round(max(-1.0, min(1.0, sx)) * travel)
        dy = y + c + round(max(-1.0, min(1.0, sy)) * travel)   # +y is up on screen
        oled.fill_rect(dx - 1, dy - 1, 3, 3, 1)          # 3x3 dot

    # Top row: pots in the corners, button diamonds between them
    gauge(12, 13, 11, pots[0])
    diamond(42, 13, btns[0:4])
    diamond(85, 13, btns[4:8])
    gauge(115, 13, 11, pots[1])

    # Bottom row: joysticks
    stick(6, 32, 30, axes[0], axes[1])
    stick(92, 32, 30, axes[2], axes[3])

    # Bottom center: link status
    if link.is_connected():
        draw_centered("ESPNOW", 64, 34)
        draw_centered(f"{link.rssi}dB", 64, 46)
    else:
        draw_centered("NO", 64, 34)
        draw_centered("LINK", 64, 46)
