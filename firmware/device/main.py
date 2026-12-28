"""
ASME SDC 2027 ESP-NOW Transmitter
=================================
A MicroPython-based handheld transmitter for the ASME SDC 2027 robot.
Handles joystick, potentiometer, and button input, ESP-NOW wireless
control with telemetry, OLED status display, IP5306 battery charging
and power management, and fail-safe link loss detection.

Hardware:
    - ESP32-S3-DevKitC-1 N16R8 microcontroller (MicroPython)
    - SSD1306 128x64 OLED via I2C (SDA=41, SCL=42, addr 0x3C)
    - IP5306-I2C charger/boost on shared I2C bus (addr 0x75)
    - IP5306 interrupt on Pin 39, soft power key on Pin 40
    - Left joystick: X=1, Y=2
    - Right joystick: X=4, Y=5
    - Potentiometers on Pins 6 and 7
    - Battery voltage sense on Pin 8 (100k/100k divider)
    - Push buttons on Pins 11-18 (active low, internal pull-ups)
    - Status LED on Pin 38
    - Expansion header: GPIO 9, 10, 21, 48, UART0 TX=43, RX=44
    - Native USB on Pins 19/20 (REPL and programming via J2)
    - Single 18650 Li-ion cell, USB-C charging

Classes:
    None

Author: Seth Hibpshman
Firmware Validation: Kailyyie-Madison Scholz
License: GNU GPL v3
"""

from machine import Pin, I2C, PWM, ADC, Timer
from time import sleep, ticks_ms, ticks_diff
import config
import ssd1306
import gfx
import display
import inputs
import power
import link


def input_update():
    for i, btn in enumerate(inputs.buttons):
        inputs.btn_vals[i] = btn.value()
    for i, pot in enumerate(inputs.pots):
        inputs.pot_vals[i] = pot.read_u16()
    for i in range(len(inputs.joys)):
        inputs.joy_vals[i] = inputs.read_joy(i)
    power.fuel_val = power.fuel.read_u16()

def control_update(timer):
    """Runs every SEND_PERIOD_MS, even in the middle of drawing a screen."""
    input_update()
    link.send_controls(inputs.joy_vals, inputs.pot_vals, inputs.btn_vals)

# INITIALIZATION ########################
ip = power.IP5306()
screens = ['batt', 'inputs', 'link']
screen_idx = 0
control_timer = Timer(0)
control_timer.init(period=config.SEND_PERIOD_MS, mode=Timer.PERIODIC, callback=control_update)

# TEST CODE BELOW #######################
try:
    while True:
        # Short press on SW9 moves to the next screen
        if ip.button_event() == "short":
            screen_idx = (screen_idx + 1) % len(screens)

        display.oled.fill(0)
        if screens[screen_idx] == 'batt':
            display.draw_battery_screen(ip)
        elif screens[screen_idx] == 'inputs':
            display.draw_inputs_screen()
        elif screens[screen_idx] == 'link':
            display.draw_link_screen()
        display.show()

        sleep(0.05)
finally:
    control_timer.deinit()   # If the program stops, stop sending so the robot fails safe

# input_update()
# draw_centered('Hello World!',64,10)
# display.led.value(1)
# print(inputs.btn_vals)
# print(inputs.pot_vals)
# print(inputs.joy_vals)
# print(f'Battery Voltage: {power.batt_voltage()} which is {power.batt_percent()}%.')
# print(ip)
