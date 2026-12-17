# Design architecture (v3)

Author: Dax Lennox. Builds on the Design Architecture draft of 2024-10-24 (see [versions](../versions/README.md)).

## System architecture
A wrist-worn device that estimates how stressed or calm the wearer is from pulse, breathing and skin signals, shows a short supportive prompt, and logs check-ins.

**General uses:** stress relief (breathing prompts when arousal rises), mood journaling, survey and study response logging (each prompt can be rated 1 to 5 and exported as CSV), focus and study breaks, and a platform for research on wearable sensing.

```
 PPG sensor ─┐                      ┌─> display (message)
 GSR front end ─┼─> MCU + NPU ──────┼─> haptic motor
 skin temp ───┤   (features, model, ├─> BLE module ─> phone (check-ins, safety notice)
 motion (IMU) ┘    baseline, safety) └─> check-in log (CSV)
```

| Block | Part (reference) | Notes |
|---|---|---|
| MCU with NPU | NXP MCX N947 | Dual Cortex-M33 plus eIQ Neutron NPU. Package to be confirmed against the datasheet. |
| Wireless | ESP32-C3 module | Bluetooth LE to phone |
| Pulse / SpO2 | MAX30102 | Skin side, centre of case back |
| Skin conductance | 2 stainless electrodes, 6 mm | Either side of the optical window |
| Skin temperature | TMP117 | |
| Display | 1.28 in round touch LCD (GC9A01 + CST816S) | 240 x 240 |
| Battery | 1S LiPo 30 x 17 x 4 mm, UN38.3 certified | |
| Charger | MCP73831 | |
| Connector | USB-C | |
| Feedback | haptic motor | |

## Mechanical design
Source: [cad/moodband_case.py](../cad/moodband_case.py) (CadQuery, exports STEP and STL). Case 42 mm across, **11.8 mm overall height** (limit 12.7 mm). Interior 38.8 mm holds the 36 mm PCB and the battery (diagonal 34.5 mm). Strap lugs for a 20 mm band, optical window and two electrode holes in the back, USB-C cutout at 6 o'clock, two button slots at 3 o'clock. Printable in resin or MJF nylon. The script asserts the height and battery fit.

![assembled](../images/cad_assembled.png) ![exploded](../images/cad_exploded.png)

## Electrical design
Round 36 mm board, mock layout in [pcb/](../pcb) (Gerber, drill, BOM, netlist, pick and place; regenerate with `python pcb/generate.py`, check with `python pcb/verify.py`). Skin-side: optical sensor, temperature sensor, electrodes. Top side: MCU, wireless module, charger, USB-C, display connector, switches, battery and motor pads.

![top](../images/pcb_top.png) ![bottom](../images/pcb_bottom.png)

## Firmware design
Portable C99 in [firmware/core](../firmware/core), no heap, no OS calls.

1. `mb_ppg` (50 Hz), `mb_gsr` (10 Hz), `mb_slow` (1 Hz) take raw samples.
2. Every 30 s `mb_window` yields 7 features: heart rate, HRV (RMSSD), breathing rate, skin conductance level, skin conductance responses per minute, skin temperature, motion.
3. First 10 calm windows (5 min) set the wearer's **baseline**; features are expressed as change from baseline.
4. A 7-12-5 neural network gives probabilities; below 50% the result is "not sure".
5. When the wearer corrects a result, `mb_learn` trains the output layer on the device (**edge learning**).
6. `mb_message` picks a prompt; `mb_log_row` writes a CSV row (time, state, confidence, 1 to 5 rating, features).
7. Safety: if pulse is missing or outside 40 to 150 bpm for 60 s while the wearer is still and the device is worn, a 30 s countdown starts; unless cancelled, the phone is notified once, then a 5 min cooldown.

## Test plan
| Level | What | Status |
|---|---|---|
| Unit (PC) | 22 checks in [firmware/tests/test_core.c](../firmware/tests/test_core.c): model matches Python, recovers heart rate, breathing, skin conductance from synthetic signals, baseline, classification, edge learning, safety countdown and cancel, exercise and not-worn cases | **Passing** |
| Model | Held-out synthetic people, confusion matrix | Done (not a real-world result) |
| Geometry | Height and battery fit asserted when CAD is built; Gerber outline and holes verified | Passing |
| Bench | Sensor accuracy against a reference pulse oximeter and chest strap | Not yet |
| Human study | Consented recordings with self-reported mood to retrain and validate | Not yet |
| Acceptance | Wearable under 12.7 mm, 8 h battery, no skin irritation after 4 h | Not yet |

## Change log
See [versions/README.md](../versions/README.md) and [corrections.md](corrections.md).
