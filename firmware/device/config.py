"""
config.py
=========
Every pin number, address, and tuning constant for the transmitter.
No other file should contain a raw pin number. If the hardware changes,
this is the only file that changes.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from machine import I2C, Pin

# I2C BUS (shared: OLED + IP5306) #######
I2C_ID = 0
PIN_SCL = 42
PIN_SDA = 41
I2C_FREQ = 400000
i2c = I2C(I2C_ID, scl=Pin(PIN_SCL), sda=Pin(PIN_SDA), freq=I2C_FREQ)

def set_i2c_freq(freq):
    """Change the speed of the shared bus."""
    I2C(I2C_ID, scl=Pin(PIN_SCL), sda=Pin(PIN_SDA), freq=freq)

# OLED ##################################
OLED_ADDR = 0x3C
OLED_W = 128
OLED_H = 64

# IP5306-I2C ############################
IP5306_ADDR = 0x75
IP5306_FREQ = 100000       # At 400 kHz it misses about 5% of reads and can upset the OLED
PIN_KEY_CTRL = 40          # Drives Q1, pulse high to "press" the power key
PIN_IP5306_INT = None      # Set to 39 once R5 is fitted (INT voltage needs to be confirmed safe)

# BATTERY ###############################
PIN_BATT = 8               # Fuel gauge pin
BATT_DIVIDER = 2.036       # (R1 + R2) / R2 is 2.0, adjusted to match a multimeter (3.95 V, screen said 3.88 V).
                           # To redo: multiply by multimeter volts / screen volts
# Typical Li-ion cell, (voltage, percent). Not a straight line: it stays near
# 3.8 V for most of the charge, then drops quickly.
BATT_CURVE = ((3.20, 0), (3.45, 5), (3.68, 10), (3.74, 20), (3.77, 30), (3.79, 40),
              (3.82, 50), (3.87, 60), (3.92, 70), (3.98, 80), (4.06, 90), (4.20, 100))
BATT_LOW = 20              # Percent, the center LED blinks slowly at or below this

# ANALOG INPUTS (ADC1 only) #############
# Order matters: lx, ly, rx, ry
PIN_AXES = (1, 2, 4, 5)
PIN_POTS = (6, 7)

# BUTTONS (active low, internal pull-ups)
BUTTON_PINS = (11, 12, 13, 14, 15, 16, 17, 18)

# STATUS LED ############################
PIN_LED = 38

# CALIBRATION ###########################
# Raw joystick readings, from the Calibrate menu. Order: lx, ly, rx, ry
JOY_LOW = (488, 498, 512, 521)
JOY_CENTER = (24413, 24906, 25638, 26084)   # Sticks released, radio on
JOY_HIGH = (60947, 60921, 60958, 60874)
JOY_DEADZONE = 2000        # Raw counts around center that still read as centered
# TODO: calibrate the pots and voltage divider

# SETTINGS MENU #########################
# Defaults for everything the menu can change (and JOY_LOW, JOY_CENTER, JOY_HIGH above).
# Values saved from the menu are in settings.json on the board and win over these.
LINK_LED = True            # Center LED on while the robot is connected. Warnings blink either way
START_SCREEN = 3           # 0 = Battery, 1 = Inputs, 2 = Signal, 3 = Overview

# LINK (ESP-NOW) ########################
PEER_MAC = b'\x9c\x13\x9e\xac\x45\xf8'   # Robot (test device for now)
WIFI_CHANNEL = 3           # Both ends must match. Avoid 1, 6 and 11, routers there cause 50 ms delays
RADIO_RATE = 0x0B          # 6 Mbps. Default is 1 Mbps, faster packets spend less time in the air
SEND_PERIOD_MS = 10        # Controls sent every 10 ms (100 Hz)
SEND_TIMEOUT_MS = 50       # Stop waiting for the radio to finish a packet after this long
LINK_TIMEOUT_MS = 250      # No packets for this long = link lost
