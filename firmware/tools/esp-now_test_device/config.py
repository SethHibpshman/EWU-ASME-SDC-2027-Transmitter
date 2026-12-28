"""
config.py
=========
Every pin number, address, and tuning constant for the ESP-NOW test device.
No other file should contain a raw pin number. If the hardware changes,
this is the only file that changes.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from machine import I2C, Pin

# I2C BUS (OLED) #######
I2C_ID = 0
PIN_SCL = 42
PIN_SDA = 41
I2C_FREQ = 400000
i2c = I2C(I2C_ID, scl=Pin(PIN_SCL), sda=Pin(PIN_SDA), freq=I2C_FREQ)

# OLED ##################################
OLED_ADDR = 0x3C
OLED_W = 128
OLED_H = 64

# LINK (ESP-NOW) ########################
PEER_MAC = b'\x9c\x13\x9e\xac\x52\xd0'   # Transmitter
WIFI_CHANNEL = 3           # Both ends must match. Avoid 1, 6 and 11, routers there cause 50 ms delays
RADIO_RATE = 0x0B          # 6 Mbps. Default is 1 Mbps, faster packets spend less time in the air
LINK_TIMEOUT_MS = 250      # No packets for this long = link lost
