# Corrections to the earlier documents

Things in the v0 to v2 documents that were incorrect, inconsistent or impossible as written, and what v3 does instead.

| # | Earlier statement | Problem | v3 |
|---|---|---|---|
| 1 | "Neural networking CPU (NXP) to train AI" | Training does not happen on a wearable MCU. What is needed is an MCU with an NPU for inference. | NXP MCX N947 (has the eIQ Neutron NPU) runs inference. Models are trained on a PC ([ml/train.py](../ml/train.py)). The device only adapts the last layer on-device from user corrections. |
| 2 | "Polygraph", "complete polygraph system", "lie detector" | Polygraphs do not measure emotion or lies reliably. The sensor being described is skin conductance (GSR/EDA). | Renamed to a skin-conductance sensor. No lie-detection claims anywhere. |
| 3 | Heart rate, respiration and "breathing rate" as separate monitors | Respiration and breathing rate are the same thing. A separate respiration sensor is unnecessary. | One optical sensor gives pulse; breathing rate is derived from slow variation in the same signal. |
| 4 | Detect regret and love | These cannot be separated from other states using pulse, breathing and skin signals. | Five states are classified: calm, happy, angry, afraid, sad. The wearer can log anything else by hand. |
| 5 | "Length and width at least 1 in" | A 1.28 in display module is already about 35 mm (1.4 in). | Case is 42 mm across, 11.8 mm tall, inside the under-0.5-in (12.7 mm) limit. |
| 6 | Connector measured 22 x 37 x 2 mm | Too large; that is a charger board, not a connector. | A USB-C receptacle (about 9 x 3 mm cutout, [CAD](../cad/moodband_case.py)). |
| 7 | "Notifies local authorities or hospitals" | A wearable cannot automatically contact emergency services without regulatory approval and a phone link; false alarms are costly. | After a sustained abnormal reading the wearer gets a 30-second on-screen countdown; if not cancelled, the paired phone is notified. Nothing contacts emergency services. See [limitations](limitations.md). |
| 8 | "Final software design for watchOS" | watchOS is Apple's and cannot be used on custom hardware. | Portable C firmware core ([firmware/core](../firmware/core)), tested on a PC, to run bare-metal or on an RTOS. |
| 9 | "Edge learning / neural networking" with no definition | Not implementable as stated. | Defined and tested: per-wearer baseline plus online training of the output layer when the wearer corrects a result. |
| 10 | "UNxxx certified" LiPo | Incomplete. | UN38.3 (transport certification for lithium batteries). |
| 11 | Skin-sensor idea from a hobby "Arduino lie detector" page | Not a reliable source for measuring emotion. | Skin conductance is a standard measure of arousal, not of a specific emotion. Used as one input among several. |
| 12 | Doc claimed ML and PCB were "in research" | Nothing to run or review. | Trained model, parity-tested C implementation, mock board files and BOM now exist. |
| 13 | Button "inside the casing" with a notched cover | Idea fine, but the two buttons were at different heights, which a flat PCB cannot do. | Two switches side by side on the board; cover caps slide in matching wall slots ([CAD](../cad)). |

Also fixed while building: heart-rate detection missed beats when breathing shifted the signal baseline (found by the unit tests, now a band-pass beat detector).
