"""
Joystick Calibration Tool
=========================
Finds the center and full travel of both sticks. Follow the steps on the
OLED, then copy the printed lines into config.py.

Run from IDE on the transmitter with the device files loaded. The radio
sends safe values the whole time, because the readings shift by about 4%
when it is on.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from time import sleep_ms
import display
import inputs
import link

NAMES = ("LX", "LY", "RX", "RY")
MIN_TRAVEL = 8000      # Each side must move at least this far to count
END_MARGIN = 50        # Pull the ends in by 1/50 (2%) so full throw always reaches the limit


def read_axes():
    """Average 8 raw readings of every axis, and keep the radio busy."""
    totals = [0] * 4
    for _ in range(8):
        for i, joy in enumerate(inputs.joys):
            totals[i] += joy.read_u16()
        sleep_ms(1)
    link.send_controls([32768] * 4, [0, 0], [1] * 8)   # Centered, nothing pressed
    return [t // 8 for t in totals]


def button_pressed():
    return any(b.value() == 0 for b in inputs.buttons)


def message(*lines):
    display.oled.fill(0)
    for i, line in enumerate(lines):
        display.oled.text(line, 0, i * 11)
    display.show()


# STEP 1: CENTER ########################
message("CALIBRATE 1/2", "", "Let go of both", "sticks, then", "press a button")
while button_pressed():
    read_axes()
while not button_pressed():
    read_axes()
while button_pressed():
    read_axes()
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
            "Press a button" if all(moved) else "")
    done = all(moved) and button_pressed()

# RESULTS ###############################
joy_low = tuple(low[i] + (center[i] - low[i]) // END_MARGIN for i in range(4))
joy_high = tuple(high[i] - (high[i] - center[i]) // END_MARGIN for i in range(4))
message("DONE", "", "Copy the printed", "lines into", "config.py")
print("JOY_LOW =", joy_low)
print("JOY_CENTER =", tuple(center))
print("JOY_HIGH =", joy_high)
