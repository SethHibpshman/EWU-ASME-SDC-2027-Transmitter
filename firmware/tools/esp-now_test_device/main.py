"""
ESP-NOW Test Device
=================================
A simple device with a screen to test the ESP-NOW protocol.

Hardware:
    - ESP32-S3-DevKitC-1 N16R8 microcontroller (MicroPython)
    - SSD1306 128x64 OLED via I2C (SDA=41, SCL=42, addr 0x3C)

Classes:
    None

Author: Seth Hibpshman
License: GNU GPL v3
"""

from machine import Pin, I2C, PWM, ADC
from time import sleep, ticks_ms, ticks_diff
import config
import ssd1306
import gfx
import display
import inputs
import power


def input_update():
    for i, btn in enumerate(inputs.buttons):
        inputs.btn_vals[i] = btn.value()
    for i, pot in enumerate(inputs.pots):
        inputs.pot_vals[i] = pot.read_u16()
    for i, joy in enumerate(inputs.joys):
        inputs.joy_vals[i] = joy.read_u16()
    power.fuel_val = power.fuel.read_u16()

# INITIALIZATION ########################


# TEST CODE BELOW #######################
while True:
    display.oled.fill(0)
    display.draw_inputs_screen()
    display.oled.show()

    sleep(0.05)

    # input_update()
    # draw_centered('Hello World!',64,10)
    # display.led.value(1)
    # print(inputs.btn_vals)
    # print(inputs.pot_vals)
    # print(inputs.joy_vals)
    # print(f'Battery Voltage: {power.batt_voltage()} which is {power.batt_percent()}%.')
    # print(ip)