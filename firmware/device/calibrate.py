"""
calibrate.py
=========
Guided joystick calibration. Finds the center and full travel of both
sticks and saves them. Opened from the settings menu.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from time import sleep, sleep_ms
from settings import settings, save
import display
import inputs

NAMES = ("LX", "LY", "RX", "RY")
MIN_TRAVEL = 8000      # Each side must move at least this far to count
END_MARGIN = 50        # Pull the ends in by 1/50 (2%) so full throw always reaches the limit

# FUNCTIONS #############################
def read_axes():
    """Average 8 raw readings of every axis."""
    totals = [0] * 4
    for _ in range(8):
        for i, joy in enumerate(inputs.joys):
            totals[i] += joy.read_u16()
        sleep_ms(1)
    return [t // 8 for t in totals]

def button_pressed():
    return any(b.value() == 0 for b in inputs.buttons)

def message(*lines):
    display.oled.fill(0)
    for i, line in enumerate(lines):
        display.oled.text(line, 0, i * 11)
    display.show()

def wait_for_button(pressed, ip):
    """Wait until a button is pressed (or all are released). False if SW9 cancels."""
    while button_pressed() != pressed:
        if ip.button_event():
            return False
        sleep_ms(20)
    return True

def calibrate_joysticks(ip):
    """Walk through both steps on the OLED, then save. True if saved.
    SW9 cancels and keeps the old values. The radio stays on, because the
    readings shift by about 4% without it."""

    # STEP 1: CENTER ########################
    message("CALIBRATE 1/2", "", "Let go of both", "sticks, then", "press a button", "SW9 = cancel")
    for pressed in (False, True, False):
        if not wait_for_button(pressed, ip):
            return False
    message("CALIBRATE 1/2", "", "Hands off...")
    sleep_ms(500)
    samples = [read_axes() for _ in range(100)]
    center = [sorted(s[i] for s in samples)[50] for i in range(4)]

    # STEP 2: FULL TRAVEL ###################
    low = list(center)
    high = list(center)
    done = False
    while not done:
        for _ in range(10):
            for i, value in enumerate(read_axes()):
                low[i] = min(low[i], value)
                high[i] = max(high[i], value)
        moved = [center[i] - low[i] > MIN_TRAVEL and high[i] - center[i] > MIN_TRAVEL
                 for i in range(4)]
        message("CALIBRATE 2/2", "Circle sticks",
                " ".join(n if ok else "--" for n, ok in zip(NAMES, moved)), "",
                "Press a button" if all(moved) else "", "SW9 = cancel")
        if ip.button_event():
            return False
        done = all(moved) and button_pressed()

    # RESULTS ###############################
    settings["joy_low"] = [low[i] + (center[i] - low[i]) // END_MARGIN for i in range(4)]
    settings["joy_center"] = center
    settings["joy_high"] = [high[i] - (high[i] - center[i]) // END_MARGIN for i in range(4)]
    saved = save()
    message("SAVED" if saved else "SAVE FAILED")
    sleep(1)
    return saved
