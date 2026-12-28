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

# OLED ##################################
OLED_ADDR = 0x3C
OLED_W = 128
OLED_H = 64

# IP5306-I2C ############################
IP5306_ADDR = 0x75
PIN_KEY_CTRL = 40          # Drives Q1, pulse high to "press" the power key
PIN_IP5306_INT = None      # Set to 39 once R5 is fitted (INT voltage needs to be confirmed safe)

# BATTERY ###############################
PIN_BATT = 8               # Fuel gauge pin
V_EMPTY = 3.2              # Voltage considered empty
V_FULL = 4.2               # Voltage considered full

# ANALOG INPUTS (ADC1 only) #############
# Order matters: lx, ly, rx, ry
PIN_AXES = (1, 2, 4, 5)
PIN_POTS = (6, 7)

# BUTTONS (active low, internal pull-ups)
BUTTON_PINS = (11, 12, 13, 14, 15, 16, 17, 18)

# STATUS LED ############################
PIN_LED = 38

# CALIBRATION ###########################
# Raw joystick readings, from tools/calibrate_joysticks.py. Order: lx, ly, rx, ry
JOY_LOW = (488, 498, 512, 521)
JOY_CENTER = (24413, 24906, 25638, 26084)   # Sticks released, radio on
JOY_HIGH = (60947, 60921, 60958, 60874)
JOY_DEADZONE = 2000        # Raw counts around center that still read as centered
# TODO: calibrate the pots and voltage divider

# LINK (ESP-NOW) ########################
PEER_MAC = b'\x9c\x13\x9e\xac\x45\xf8'   # Robot (test device for now)
WIFI_CHANNEL = 3           # Both ends must match. Avoid 1, 6 and 11, routers there cause 50 ms delays
RADIO_RATE = 0x0B          # 6 Mbps. Default is 1 Mbps, faster packets spend less time in the air
SEND_PERIOD_MS = 10        # Controls sent every 10 ms (100 Hz)
SEND_TIMEOUT_MS = 50       # Stop waiting for the radio to finish a packet after this long
LINK_TIMEOUT_MS = 250      # No packets for this long = link lost
