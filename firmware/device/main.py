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
    - Status LED on Pin 38 (on = robot connected, fast blink = signal lost,
      slow blink = battery low)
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
import menu
from settings import settings


def input_update():
    for i, btn in enumerate(inputs.buttons):
        inputs.btn_vals[i] = btn.value()
    for i, pot in enumerate(inputs.pots):
        inputs.pot_vals[i] = pot.read_u16()
    for i in range(len(inputs.joys)):
        inputs.joy_vals[i] = inputs.read_joy(i)
    power.fuel_update()

def led_update():
    """Center LED. Warnings blink even if the link LED is turned off."""
    if not link.is_connected():
        display.led.value(ticks_ms() // 125 % 2)          # Signal lost: 4 fast blinks per second
    elif power.batt_low:
        display.led.value(ticks_ms() // 500 % 2)          # Battery low: 1 slow blink per second
    else:
        display.led.value(settings["link_led"])

def control_update(timer):
    """Runs every SEND_PERIOD_MS, even in the middle of drawing a screen."""
    global controls_live
    led_update()
    input_update()
    if menu.settings_menu_open:
        controls_live = False
    elif not controls_live:
        controls_live = blocking_input() is None
    if controls_live:
        link.send_controls(inputs.joy_vals, inputs.pot_vals, inputs.btn_vals)
    else:
        link.send_controls(JOYS_SAFE, inputs.pot_vals, BTNS_SAFE)

def blocking_input():
    """Name the first stick or button that isn't released, or None if all are.
    A stick counts as released below half way, so a center that has shifted
    a little can't lock the controls."""
    for i, name in enumerate(("LX", "LY", "RX", "RY")):
        if not 16384 < inputs.joy_vals[i] < 49152:
            return name
    for i, val in enumerate(inputs.btn_vals):
        if val == 0:
            return f"Button {i + 1}"
    return None

# INITIALIZATION ########################
ip = power.IP5306()
ip.button_event()        # Clear the press that turned the board on
screens = ['batt', 'inputs', 'signal', 'overview']   # Same order as start_screens in menu.py
screen_idx = settings["start_screen"]
# Sent while the menu is open, so using it can't drive the robot. Real controls
# come back once everything is let go. At power-on they are live right away.
JOYS_SAFE = (32768, 32768, 32768, 32768)   # Sticks centered
BTNS_SAFE = (1, 1, 1, 1, 1, 1, 1, 1)       # Nothing pressed (active low)
controls_live = True
control_timer = Timer(0)
control_timer.init(period=config.SEND_PERIOD_MS, mode=Timer.PERIODIC, callback=control_update)

# TEST CODE BELOW #######################
try:
    while True:
        power.batt_update(ip)

        # Hold SW9 to open or close the settings menu. A short press selects
        # in the menu, or moves to the next screen when it is closed.
        event = ip.button_event()
        if event == "long":
            menu.settings_menu_toggle()
        elif event == "short":
            if menu.settings_menu_open:
                menu.settings_menu_press(ip)
            else:
                screen_idx = (screen_idx + 1) % len(screens)

        if menu.settings_menu_open:
            menu.settings_menu_update()
            sleep(0.05)
            continue

        display.oled.fill(0)
        if not controls_live:
            display.draw_centered("Release sticks", 64, 12)
            display.draw_centered("and buttons", 64, 24)
            display.draw_centered(blocking_input() or "", 64, 44)
        elif screens[screen_idx] == 'batt':
            display.draw_battery_screen()
        elif screens[screen_idx] == 'inputs':
            display.draw_inputs_screen()
        elif screens[screen_idx] == 'signal':
            display.draw_signal_screen()
        elif screens[screen_idx] == 'overview':
            display.draw_overview_screen()
        display.show()

        sleep(0.05)
finally:
    control_timer.deinit()   # If the program stops, stop sending so the robot fails safe
    display.led.value(0)

# input_update()
# draw_centered('Hello World!',64,10)
# display.led.value(1)
# print(inputs.btn_vals)
# print(inputs.pot_vals)
# print(inputs.joy_vals)
# print(f'Battery Voltage: {power.batt_voltage()} which is {power.batt_percent()}%.')
# print(ip)
