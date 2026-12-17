# v1a: Design Architecture, draft 1 (2024-10-24)

First structured design document. Index: System Architecture, Mechanical, Electrical, Firmware, Design Testing Plan, Acceptance Testing Summary, Quality Testing Summary, Change Log. **Only System Architecture was started; everything else was TBD.**

**Decisions recorded**
- 1.28 in touchscreen LCD.
- 3.7 V LiPo, about 30 x 17 x 4 mm, UN38.3-certified, with a charger chip (Microchip, TI or Diodes Inc. suggested).
- USB-C for charging. The first connector found measured 22 x 37 x 2 mm and was noted as too big.
- Buttons inside the case, pressed through a cover with a notch.
- Heart-rate sensor (about 0.625 in) is the largest part after the screen. Target: length and width at least 1 in, height under 0.5 in.
- Alert flow: the wearer is warned 30 seconds before anyone is notified, in case of a misreading.
- Prove the circuit on a dev board first, then move to a custom PCB with no dev boards in the final device.

**Open questions in the draft:** is a camera needed (no), how it charges (USB-C), exact part numbers. All answered in v3, see [../../docs/design-architecture.md](../../docs/design-architecture.md).
