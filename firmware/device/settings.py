"""
settings.py
=========
Everything the settings menu can change. Saved to flash, so it lasts
through a power cycle.

Author: Seth Hibpshman
License: GNU GPL v3
"""

import json
import os
import config

SETTINGS_FILE = "/settings.json"

settings = {
    # Default values, replaced by the saved ones in load()
    "link_led":      config.LINK_LED,
    "start_screen":  config.START_SCREEN,
    "joy_low":       list(config.JOY_LOW),
    "joy_center":    list(config.JOY_CENTER),
    "joy_high":      list(config.JOY_HIGH),
}

def save():
    """Write every setting to flash. True if it worked.
    Writes a second file first, so losing power halfway keeps the old one."""
    try:
        with open(SETTINGS_FILE + ".new", "w") as f:
            json.dump(settings, f)
        os.rename(SETTINGS_FILE + ".new", SETTINGS_FILE)
        return True
    except OSError:
        return False

def calibration_ok(low, center, high):
    """True if these are 4 usable numbers each, with travel on both sides."""
    for values in (low, center, high):
        if not isinstance(values, list) or [type(v) for v in values] != [int] * 4:
            return False
    return all(low[i] + config.JOY_DEADZONE < center[i] < high[i] - config.JOY_DEADZONE
               for i in range(4))

def load():
    """Replace the defaults with the saved values. Anything missing or
    damaged keeps its default."""
    try:
        with open(SETTINGS_FILE) as f:
            saved = json.load(f)
    except (OSError, ValueError):       # No file yet, or not readable
        return
    if not isinstance(saved, dict):
        return
    if isinstance(saved.get("link_led"), bool):
        settings["link_led"] = saved["link_led"]
    if saved.get("start_screen") in (0, 1, 2, 3):
        settings["start_screen"] = saved["start_screen"]
    if calibration_ok(saved.get("joy_low"), saved.get("joy_center"), saved.get("joy_high")):
        for key in ("joy_low", "joy_center", "joy_high"):
            settings[key] = saved[key]

load()
