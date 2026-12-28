"""
ESP-NOW Test Device
=================================
A simple device with a screen to test the ESP-NOW protocol. Stands in for
the robot: shows the remote's inputs live and answers with telemetry.

Hardware:
    - ESP32-S3-DevKitC-1 N16R8 microcontroller (MicroPython)
    - SSD1306 128x64 OLED via I2C (SDA=41, SCL=42, addr 0x3C)

Classes:
    None

Author: Seth Hibpshman
License: GNU GPL v3
"""

from time import sleep
import display
import link

# MAIN LOOP #############################
# Receiving and answering happens by itself in link.py
while True:
    link.fail_safe()
    display.oled.fill(0)
    display.draw_inputs_screen()
    display.show()

    sleep(0.01)
