"""
menu.py
=========
Settings menu, ported from MorseDeck Terminal. The left stick replaces the
rotary encoder and SW9 replaces its button.

Author: Seth Hibpshman
License: GNU GPL v3
"""

from machine import reset
from time import sleep, ticks_ms, ticks_diff
from display import oled, oled_gfx, draw_centered, show
from settings import settings, save
import inputs
import calibrate

# SETTINGS MENU #########################
settings_menu_items = [
    # Tuples of (display label, key). Headings skip selection and editing.
    ("CONTROLS",      "heading"),
    ("Calibrate",     "calibrate"),
    ("DISPLAY",       "heading"),
    ("Link LED",      "link_led"),
    ("Start Screen",  "start_screen"),
    ("OTHER",         "heading"),
    ("Reset",         "reset"),
]
start_screens = ['Battery', 'Inputs', 'Signal', 'Overview']   # Same order as screens in main.py

settings_menu_open              = False  # Tracks if settings menu is open, starts closed
settings_menu_selected          = 1   # Currently highlighted menu item index
settings_menu_scroll            = 0   # Top-most visible menu item index (for scrolling)
settings_menu_line_height       = 10  # Pixels per menu row
settings_menu_max_visible_lines = 6   # How many rows fit on screen at once
settings_menu_in_scrollable_menu = 0  # Mode constant: browsing the menu
settings_menu_in_editing_menu    = 1  # Mode constant: editing a value
settings_menu_current_menu_mode  = settings_menu_in_scrollable_menu  # Start in scroll mode

STICK_REPEAT_MS = 300     # Time between steps while the stick is held
last_step_ms    = None    # When the stick last made a step, None = stick is centered

# FUNCTIONS #############################
def settings_menu_draw_menu():
    """
    Render the settings menu in either scrollable or editing mode.

    Scrollable mode shows a highlighted list of menu items.
    Editing mode shows the selected item's current value and allows changes.
    Headings are underlined and cannot be selected.
    """
    oled.fill(0)
    global settings_menu_scroll

    # EDITING MENU ########################
    if settings_menu_current_menu_mode == settings_menu_in_editing_menu:
        label, key = settings_menu_items[settings_menu_selected]
        draw_centered(label, 64, 18)
        draw_centered(value_to_str(key, settings[key]), 64, 36)
        show()
        return

    # SCROLLABLE SETTINGS MAIN MENU ########################
    # Keep heading visible when the first item beneath it is selected
    extra_heading_line = 0
    if settings_menu_selected == 1:
        extra_heading_line = 1

    if settings_menu_selected < settings_menu_scroll + extra_heading_line:
        settings_menu_scroll = settings_menu_selected - extra_heading_line
    elif settings_menu_selected >= settings_menu_scroll + settings_menu_max_visible_lines:
        settings_menu_scroll = settings_menu_selected - settings_menu_max_visible_lines + 1

    # Render only the visible window of items
    for i in range(settings_menu_scroll, min(settings_menu_scroll + settings_menu_max_visible_lines, len(settings_menu_items))):
        pixel_y = (i - settings_menu_scroll) * settings_menu_line_height
        label, key = settings_menu_items[i]

        if key == "heading":
            oled.text(label, 4, pixel_y + 1, 1)
            oled_gfx.fill_rect(4, pixel_y + 9, len(label) * 8, 1, 1)  # Underline
        else:
            if i == settings_menu_selected:
                # Highlight selected item: white bar, black text
                oled_gfx.fill_rect(0, pixel_y + 1, 128, settings_menu_line_height - 2, 1)
                oled.text(label, 12, pixel_y + 1, 0)
            else:
                oled.text(label, 12, pixel_y + 1, 1)
    show()

def value_to_str(key, menu_value):
    """Convert a settings value to a human-readable string for the editing menu."""
    if key == "start_screen":
        return start_screens[menu_value]
    if key == "link_led":
        return "Enabled" if menu_value else "Disabled"
    return str(menu_value)

def stick_delta():
    """Turn the left stick into encoder steps: +1 for down, -1 for up, 0 for none.
    Steps once right away, then repeats while the stick is held."""
    global last_step_ms
    y = inputs.joy_vals[1]
    if 16384 < y < 49152:               # Less than half way
        last_step_ms = None
        return 0
    if last_step_ms is not None and ticks_diff(ticks_ms(), last_step_ms) < STICK_REPEAT_MS:
        return 0
    last_step_ms = ticks_ms()
    return 1 if y > 32768 else -1

def stick_handler(delta):
    """
    Handle stick steps in both scrollable and editing menu modes.

    In scrollable mode, moves the selection cursor while skipping headings.
    In editing mode, changes the selected setting's value.
    """
    global settings_menu_selected

    # SCROLLABLE SETTINGS MAIN MENU ########################
    if settings_menu_current_menu_mode == settings_menu_in_scrollable_menu:
        next_index = settings_menu_selected
        while True:
            next_index = (next_index + delta) % len(settings_menu_items)
            key = settings_menu_items[next_index][1]
            if key not in ["heading"]:  # Skip headings, allow action items
                break
        settings_menu_selected = next_index

    # EDITING MENU ##########################################
    elif settings_menu_current_menu_mode == settings_menu_in_editing_menu:
        key = settings_menu_items[settings_menu_selected][1]
        menu_value = settings[key]
        if key == "link_led":
            settings[key] = not menu_value                      # Toggle bool
        elif key == "start_screen":
            settings[key] = (menu_value + delta) % len(start_screens)

def settings_menu_toggle():
    """Long press: open the menu at the top, or close it."""
    global settings_menu_open, settings_menu_current_menu_mode
    global settings_menu_selected, settings_menu_scroll
    if settings_menu_open and settings_menu_current_menu_mode == settings_menu_in_editing_menu:
        save()                          # Closed in the middle of an edit
    settings_menu_open = not settings_menu_open
    settings_menu_current_menu_mode = settings_menu_in_scrollable_menu
    settings_menu_selected = 1          # First non-heading item
    settings_menu_scroll   = 0

def settings_menu_press(ip):
    """Short press: run an action, or toggle between scroll and edit mode."""
    global settings_menu_current_menu_mode
    key = settings_menu_items[settings_menu_selected][1]
    if key == "calibrate":
        calibrate.calibrate_joysticks(ip)
    elif key == "reset":
        device_reset()
    elif settings_menu_current_menu_mode == settings_menu_in_scrollable_menu:
        settings_menu_current_menu_mode = settings_menu_in_editing_menu
    else:
        save()
        settings_menu_current_menu_mode = settings_menu_in_scrollable_menu

def settings_menu_update():
    """Run one pass of the open menu. Call this every loop."""
    delta = stick_delta()
    if delta:
        stick_handler(delta)
    settings_menu_draw_menu()

def device_reset():
    """Show an animated reset countdown on the OLED then hard-reset the device."""
    for i in range(0, 4):
        oled.fill(0)
        draw_centered("Resetting" + "." * i, 64, 28)
        show()
        sleep(0.5)
    reset()
