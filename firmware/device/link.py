"""
link.py
=========
Two-way ESP-NOW link. Sends the controls to the robot and receives
telemetry back.

Author: Seth Hibpshman
License: GNU GPL v3
"""
# b'\x9c\x13\x9e\xac\x52\xd0' TRANSMITTER
# b'\x9c\x13\x9e\xac\x45\xf8' ROBOT

import struct
import network
import espnow
from time import ticks_ms, ticks_us, ticks_diff
from config import PEER_MAC, WIFI_CHANNEL, RADIO_RATE, SEND_TIMEOUT_MS, LINK_TIMEOUT_MS

# PACKETS ###############################
# Both ends must use the same formats. "<" = little endian, no padding.
# Controls:  type, sequence, time sent (us), lx, ly, rx, ry, pot 1, pot 2, buttons
# Telemetry: type, sequence and time copied from the controls packet,
#            packets lost, signal strength (dBm) at the robot
CONTROLS_FORMAT = "<BHI6HB"
TELEMETRY_FORMAT = "<BHIHb"
CONTROLS_TYPE = 0xC1
TELEMETRY_TYPE = 0x71

# INITIALIZATION ########################
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.disconnect()                       # Never join a router, it would change the channel
wlan.config(channel=WIFI_CHANNEL, pm=wlan.PM_NONE)   # Radio always awake, power saving adds delay

radio = espnow.ESPNow()
radio.active(True)
radio.config(rate=RADIO_RATE)
radio.add_peer(PEER_MAC)

sequence = 0            # Counts up with every controls packet
last_tx_ms = 0          # When the last controls packet was sent
finished_before = -1    # Packets the radio had finished when it was sent
last_rx_ms = None       # When telemetry last arrived, None = never
round_trip_ms = 0       # Controls out to telemetry back
packets_lost = 0        # Counted by the robot
robot_rssi = 0          # How strongly the robot hears us, in dBm

# FUNCTIONS #############################
def send_controls(joy_vals, pot_vals, btn_vals):
    """Send one controls packet without waiting for a reply.
    Takes the raw lists from inputs.py. True if the radio accepted it.
    Skips a turn if the last packet is still going out, so old controls
    never pile up and the robot always gets the newest ones."""
    global sequence, last_tx_ms, finished_before
    finished = radio.stats()[1]
    if finished == finished_before and ticks_diff(ticks_ms(), last_tx_ms) < SEND_TIMEOUT_MS:
        return False
    finished_before = finished
    last_tx_ms = ticks_ms()

    pressed = 0
    for i, val in enumerate(btn_vals):
        if val == 0:                    # Active low
            pressed |= 1 << i
    sequence = (sequence + 1) & 0xFFFF
    packet = struct.pack(CONTROLS_FORMAT, CONTROLS_TYPE, sequence, ticks_us(),
                         *joy_vals, *pot_vals, pressed)
    try:
        radio.send(PEER_MAC, packet, False)
        return True
    except OSError:                     # Radio buffer full, the next packet replaces this one
        return False

def receive_telemetry(radio):
    """Runs by itself as soon as a packet arrives. Empties the whole buffer."""
    global last_rx_ms, round_trip_ms, packets_lost, robot_rssi
    while True:
        mac, packet = radio.recv(0)
        if mac is None:
            return
        if (mac != PEER_MAC or len(packet) != struct.calcsize(TELEMETRY_FORMAT)
                or packet[0] != TELEMETRY_TYPE):
            continue
        _, _, sent_us, packets_lost, robot_rssi = struct.unpack(TELEMETRY_FORMAT, packet)
        round_trip_ms = ticks_diff(ticks_us(), sent_us) / 1000
        last_rx_ms = ticks_ms()

def is_connected():
    """True if the robot has answered recently."""
    return last_rx_ms is not None and ticks_diff(ticks_ms(), last_rx_ms) < LINK_TIMEOUT_MS

def signal_bars():
    """Signal strength as 0 to 4 bars."""
    if not is_connected():
        return 0
    return 1 + sum(robot_rssi > level for level in (-80, -70, -60))

radio.irq(receive_telemetry)
