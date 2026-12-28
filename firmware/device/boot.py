"""
boot.py
=========
Things that need to run first, like IP5306 setup.
  - Apply the charger/boost settings (the chip forgets them when it loses power)

Author: Seth Hibpshman
License: GNU GPL v3
"""

import power

if not power.IP5306().configure():
    print("IP5306 did not answer, charger settings not applied")
