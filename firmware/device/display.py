"""
display.py
=========
Handling user feedback, including the OLED and the LED.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from machine import Pin
from config import OLED_W, OLED_H, i2c, PIN_LED
from time import ticks_ms, ticks_diff
import framebuf
import math
import ssd1306
import gfx
import power
import link
import inputs

# INITIALIZATION ########################
# LED
led = Pin(PIN_LED, Pin.OUT)
# OLED
oled     = ssd1306.SSD1306_I2C(OLED_W, OLED_H, i2c)
oled_gfx = gfx.GFX(OLED_W, OLED_H, oled.pixel, oled.hline, oled.vline)

oled_failed = False       # True after the OLED didn't answer, until it is set up again

# FUNCTIONS #############################
def show():
    """Same as oled.show(), but sent in 8 small pieces. A full screen blocks
    everything for about 25 ms, this lets the link run between pieces.
    If the OLED doesn't answer, skip the frame, the controls matter more.
    The next call sets the OLED up again in case it lost its settings."""
    global oled_failed
    try:
        if oled_failed:
            oled.init_display()         # Also clears the screen, the next frame fills it
            oled_failed = False
            return
        for cmd in (ssd1306.SET_COL_ADDR, 0, OLED_W - 1,
                    ssd1306.SET_PAGE_ADDR, 0, oled.pages - 1):
            oled.write_cmd(cmd)
        buffer = memoryview(oled.buffer)
        for i in range(0, len(buffer), OLED_W):
            oled.write_data(buffer[i:i + OLED_W])
    except OSError:
        oled_failed = True

def draw_centered(text, center_x, y):
    width = len(text) * 8
    x = center_x - (width // 2)
    oled.text(text, x, y)

def draw_right_aligned(text, right_x, y):
    oled.text(text, right_x - len(text)*8, y)

def draw_big(text, center_x, y, scale):
    """Draw centered text, each pixel blown up to scale x scale."""
    width = len(text) * 8
    small = framebuf.FrameBuffer(bytearray(width), width, 8, framebuf.MONO_VLSB)
    small.text(text, 0, 0)
    x = center_x - width * scale // 2
    for px in range(width):
        for py in range(8):
            if small.pixel(px, py):
                oled.fill_rect(x + px * scale, y + py * scale, scale, scale, 1)

def draw_battery_icon(x, y, width, height, percent):
    """Battery outline, filled to match the percentage."""
    oled_gfx.rect(x, y, width - 2, height, 1)
    oled_gfx.rect(x + width - 2, y + height // 4, 2, height - height // 4 * 2, 1)   # Positive terminal
    oled.fill_rect(x + 2, y + 2, (width - 6) * percent // 100, height - 4, 1)

def draw_signal_bars(x, y, bars):
    """Four bars, 18 x 12 pixels. Missing bars are drawn as a dot."""
    for i in range(4):
        height = 3 * (i + 1) if i < bars else 1
        oled.fill_rect(x + i * 5, y + 12 - height, 3, height, 1)

def draw_stick(x, y, size, sx, sy):
    """Box with a dot that follows the stick. sx and sy are -1 to 1."""
    oled.rect(x, y, size, size, 1)
    c = size // 2
    oled.pixel(x + c, y + c, 1)                      # Center mark
    travel = c - 3                                   # Keep the dot inside the box
    dx = x + c + round(max(-1.0, min(1.0, sx)) * travel)
    dy = y + c + round(max(-1.0, min(1.0, sy)) * travel)   # +y is up on screen
    oled.fill_rect(dx - 1, dy - 1, 3, 3, 1)          # 3x3 dot

def draw_overview_screen():
    """The important parts of every other screen: signal, battery and inputs."""
    percent = power.batt_percent()

    # Top row: signal on the left, battery on the right
    if link.is_connected():
        draw_signal_bars(0, 0, link.signal_bars())
    else:
        oled.text("NO LINK", 0, 2)
    draw_right_aligned(f"{percent}%", 99, 2)
    draw_battery_icon(102, 0, 26, 12, percent)
    oled.hline(0, 15, 128, 1)

    # Second row: pots as bars above the sticks, one square per button between them
    for x, pot in zip((0, 98), inputs.pots):
        oled.rect(x, 20, 30, 7, 1)
        oled.fill_rect(x, 20, 30 * pot.read_u16() // 65535, 7, 1)
    for i, button in enumerate(inputs.buttons):
        x = 35 + i * 7 + (4 if i > 3 else 0)         # Gap between left and right buttons
        if button.value() == 0:                      # Pressed (active low)
            oled.fill_rect(x, 21, 5, 5, 1)
        else:
            oled.rect(x, 21, 5, 5, 1)

    # Bottom row: sticks, with the numbers between them
    axes = [(inputs.read_joy(i) - 32768) / 32768 for i in range(4)]
    draw_stick(0, 33, 30, axes[0], axes[1])
    draw_stick(98, 33, 30, axes[2], axes[3])
    draw_centered(f"{link.round_trip_ms:.0f} ms" if link.is_connected() else "-- ms", 64, 33)
    draw_centered(f"{power.batt_voltage():.2f}V", 64, 44)
    if power.batt_low:
        draw_centered("LOW", 64, 55)
    elif power.batt_state in ("CHARGING", "FULL"):
        draw_centered("CHARGE" if power.batt_state == "CHARGING" else "FULL", 64, 55)

def draw_battery_screen():
    percent = power.batt_percent()
    draw_big(f"{percent}%", 64, 1, 3)
    draw_battery_icon(4, 31, 120, 16, percent)
    oled.text(f"{power.batt_voltage():.2f}V", 0, 55)
    draw_right_aligned("LOW BATT" if power.batt_low else power.batt_state, 128, 55)

def draw_signal_screen():
    if link.is_connected():
        oled.text("CONNECTED", 0, 2)
        draw_signal_bars(110, 0, link.signal_bars())
        oled.hline(0, 15, 128, 1)
        oled.text(f"Signal {link.robot_rssi} dBm", 0, 21)
        oled.text(f"Delay  {link.round_trip_ms:.1f} ms", 0, 33)
        oled.text(f"Lost   {link.packets_lost}", 0, 45)
    else:
        oled.text("NO SIGNAL", 0, 2)
        oled.hline(0, 15, 128, 1)
        oled.text("Last heard:", 0, 27)
        if link.last_rx_ms is None:
            oled.text("Never", 0, 39)
        else:
            oled.text(f"{ticks_diff(ticks_ms(), link.last_rx_ms) // 1000} s ago", 0, 39)

def draw_inputs_screen():
    """Draw every input: pots as 270-degree gauges, buttons as two diamonds
    of circles (filled = pressed), sticks as boxes with a moving dot.
    Reads fresh values from inputs.py. Does not clear or show the screen."""

    # Read fresh values (0 to 65535 -> usable ranges)
    axes = [(inputs.read_joy(i) - 32768) / 32768 for i in range(4)]   # lx, ly, rx, ry: -1 to 1
    pots = [p.read_u16() / 65535 for p in inputs.pots]             # 0 to 1
    btns = [b.value() == 0 for b in inputs.buttons]                # True = pressed (active low)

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

    # Top row: pots in the corners, button diamonds between them
    gauge(12, 13, 11, pots[0])
    diamond(42, 13, btns[0:4])
    diamond(85, 13, btns[4:8])
    gauge(115, 13, 11, pots[1])

    # Bottom row: joysticks
    draw_stick(6, 32, 30, axes[0], axes[1])
    draw_stick(92, 32, 30, axes[2], axes[3])
