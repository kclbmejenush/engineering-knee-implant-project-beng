#!/usr/bin/env python3
# Engineering and Evaluating a Sensor-Integrated Knee Implant
# for Early Detection of Mechanical Failure
#
# xArm Z-axis loading script
# Description: Performs Z-axis push cycles (down = +Z), then returns home.
# Uses Ethernet IP directly (no argv/input), safer limits, auto-recover on stop.
#
# Modified from xArm-Python-SDK example 1001-move_line.py
# Changes: Hardcoded IP, Z-axis only motion, do_not_open=True,
#          clean_error/warn on init, auto-recovery pattern

import os
import sys
import time

sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))
from xarm.wrapper import XArmAPI

# ✅ Hardcode robot IP so it never tries serial
ip = "192.168.0.220"

arm = XArmAPI(ip, do_not_open=True)
arm.connect()

# Basic init
arm.clean_error()
arm.clean_warn()
arm.motion_enable(True)
arm.set_mode(0)       # position control
arm.set_state(0)      # ready
time.sleep(1)

print("Going home...")
arm.move_gohome(wait=True)
time.sleep(1)

# Read start pose
code, pose = arm.get_position(is_radian=False)
if code != 0:
    print("Failed to get position, code=", code)
    arm.disconnect()
    sys.exit(1)

print("Start pose:", pose)

# ------------------------------------------------------------------
# Z-axis loading cycle
# Pushes down by Z_PUSH_MM mm, holds, then returns to start height.
# Adjust Z_PUSH_MM and SPEED_MM_S to match your test protocol.
# ------------------------------------------------------------------
Z_PUSH_MM = 20      # mm downward (positive Z = down in this config)
SPEED_MM_S = 50     # mm/s – keep slow for load-cell safety
HOLD_SECS = 2       # seconds to hold at load
N_CYCLES = 5        # number of push cycles

x0, y0, z0, r0, p0, yw0 = pose[0], pose[1], pose[2], pose[3], pose[4], pose[5]

for cycle in range(N_CYCLES):
    print(f"\n--- Cycle {cycle + 1}/{N_CYCLES} ---")

    # Push down
    print(f"  Pushing Z down by {Z_PUSH_MM} mm ...")
    arm.set_position(
        x=x0, y=y0, z=z0 + Z_PUSH_MM,
        roll=r0, pitch=p0, yaw=yw0,
        speed=SPEED_MM_S, wait=True
    )

    # Hold
    print(f"  Holding for {HOLD_SECS}s ...")
    time.sleep(HOLD_SECS)

    # Return
    print("  Returning to start height ...")
    arm.set_position(
        x=x0, y=y0, z=z0,
        roll=r0, pitch=p0, yaw=yw0,
        speed=SPEED_MM_S, wait=True
    )
    time.sleep(0.5)

print("\nAll cycles complete. Going home...")
arm.move_gohome(wait=True)
arm.disconnect()
print("Done.")
