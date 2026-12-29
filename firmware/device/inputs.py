"""
inputs.py
=========
The setup for all user input hardware.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from machine import Pin, ADC
from config import PIN_AXES, PIN_POTS, BUTTON_PINS, JOY_DEADZONE
from settings import settings

# BUTTONS ###############################
buttons = [Pin(p, Pin.IN, Pin.PULL_UP) for p in BUTTON_PINS]   # Assigning a Pin class for each button then putting it in a list
btn_vals = [0] * len(buttons)                                  # A list containing the value of each button

# POTENTIOMETERS ########################
pots = [ADC(Pin(p), atten=ADC.ATTN_11DB) for p in PIN_POTS]    # Setting up an ADC class for each pot and putting it in a list
pot_vals = [p.read_u16() for p in pots]                        # 0 to 65535

# JOYSTICKS #############################
joys = [ADC(Pin(p), atten=ADC.ATTN_11DB) for p in PIN_AXES]    # Setting up an ADC class for each joy and putting it in a list

def read_joy(i):
    """Read one stick axis with calibration applied.
    0 to 65535, exactly 32768 when the stick is released."""
    center = settings["joy_center"][i]
    offset = joys[i].read_u16() - center
    if abs(offset) <= JOY_DEADZONE:
        return 32768
    # Stretch each side separately, starting from the edge of the deadzone
    if offset > 0:
        travel = settings["joy_high"][i] - center - JOY_DEADZONE
        return min(65535, 32768 + (offset - JOY_DEADZONE) * 32767 // travel)
    travel = center - settings["joy_low"][i] - JOY_DEADZONE
    return max(0, 32768 + (offset + JOY_DEADZONE) * 32768 // travel)

joy_vals = [read_joy(i) for i in range(len(joys))]             # 0 to 65535
