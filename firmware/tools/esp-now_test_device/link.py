"""
link.py
=========
Robot side of the two-way ESP-NOW link. Receives the controls and answers
every packet with telemetry.

Author: Seth Hibpshman
License: GNU GPL v3
"""

import struct
import network
import espnow
from time import ticks_ms, ticks_diff
from config import PEER_MAC, WIFI_CHANNEL, RADIO_RATE, LINK_TIMEOUT_MS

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

# SAFE VALUES ###########################
# Used until the first packet arrives and whenever the link is lost
JOYS_SAFE = (32768, 32768, 32768, 32768)   # Sticks centered
POTS_SAFE = (0, 0)
BTNS_SAFE = 0                              # Nothing pressed

joy_vals = JOYS_SAFE    # lx, ly, rx, ry: 0 to 65535
pot_vals = POTS_SAFE    # 0 to 65535
btn_bits = BTNS_SAFE    # One bit per button, 1 = pressed

last_sequence = None    # None = no packet yet
last_rx_ms = None       # When controls last arrived, None = never
packets_received = 0
packets_lost = 0
rssi = 0                # Signal strength in dBm

# FUNCTIONS #############################
def receive_controls(radio):
    """Runs by itself as soon as a packet arrives. Empties the whole buffer."""
    global joy_vals, pot_vals, btn_bits, last_sequence, last_rx_ms
    global packets_received, packets_lost, rssi
    while True:
        mac, packet = radio.recv(0)
        if mac is None:
            return
        if (mac != PEER_MAC or len(packet) != struct.calcsize(CONTROLS_FORMAT)
                or packet[0] != CONTROLS_TYPE):
            continue
        _, sequence, sent_us, lx, ly, rx, ry, pot_1, pot_2, btn_bits = struct.unpack(CONTROLS_FORMAT, packet)
        joy_vals = (lx, ly, rx, ry)
        pot_vals = (pot_1, pot_2)

        # Skipped sequence numbers are lost packets. A dropout isn't counted.
        # After a transmitter restart the sequence is back at the start, so
        # the lost count starts over too.
        if last_sequence is None or (not is_connected() and sequence < last_sequence):
            packets_lost = 0
        elif is_connected():
            packets_lost = (packets_lost + ((sequence - last_sequence - 1) & 0xFFFF)) & 0xFFFF
        last_sequence = sequence
        last_rx_ms = ticks_ms()
        packets_received += 1
        rssi = radio.peers_table[mac][0]

        try:
            radio.send(PEER_MAC, struct.pack(TELEMETRY_FORMAT, TELEMETRY_TYPE, sequence,
                                             sent_us, packets_lost, rssi), False)
        except OSError:                 # Radio buffer full, the next packet gets an answer
            pass

def is_connected():
    """True if controls have arrived recently."""
    return last_rx_ms is not None and ticks_diff(ticks_ms(), last_rx_ms) < LINK_TIMEOUT_MS

def fail_safe():
    """Go back to safe values if the link is lost. Call this every loop."""
    global joy_vals, pot_vals, btn_bits
    if not is_connected():
        joy_vals = JOYS_SAFE
        pot_vals = POTS_SAFE
        btn_bits = BTNS_SAFE

radio.irq(receive_controls)
