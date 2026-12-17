# Moodband

A slim wrist wearable that estimates stress and mood from pulse, breathing and skin signals, then offers a short grounding or encouragement prompt. It can also log timed check-ins, so it doubles as a mood journal or a survey-response logger.

<p align="center"><img src="images/cad_assembled.png" width="360"> <img src="images/pcb_top.png" width="330"></p>

**Uses:** stress relief (breathing prompts when arousal rises) · mood journaling · study and survey response logging · focus breaks · wearable-sensing research

## Where it's at

| Part | Status |
|---|---|
| Requirements and design documents | Done, [corrected](docs/corrections.md) |
| Enclosure CAD (STEP, STL, renders) | Done, height and fit checked by the build script |
| Custom PCB | **Mock** layout with Gerber, BOM and netlist. Not design-rule checked or fabricated |
| Firmware core (signals, baseline, model, learning, safety) | Done, 22 automated checks pass on a PC |
| Model | Trained on **synthetic** data only (see [limitations](docs/limitations.md)) |
| Sensor and display drivers for the target board | Not written |
| Phone app | Not written (the device exposes check-ins as CSV) |
| Real-world accuracy | Unknown until tested on people |

## Iterations

The design has been through five stages: idea, architecture draft, breadboard prototype, requirements revision, and this custom-hardware version. See [versions/](versions/README.md).

![v1 breadboard wiring](versions/v1-breadboard/wiring-diagram-2024-12-06.png)

<p align="center"><img src="images/bench-prototype.jpg" width="380"><br><sub>The real v1 bench prototype: electrodes on the hand, breadboard wiring, round display.</sub></p>

## Contents

| Folder | What |
|---|---|
| [docs/](docs) | [Design architecture](docs/design-architecture.md), [corrections](docs/corrections.md), [limitations](docs/limitations.md) |
| [cad/](cad) | Parametric enclosure in CadQuery, STEP and STL exports |
| [pcb/](pcb) | Mock board generator, Gerbers, drill files, [BOM](pcb/bom.csv), [netlist](pcb/netlist.csv), pick and place |
| [firmware/](firmware) | Portable C core and tests |
| [ml/](ml) | Synthetic data generator, trainer, exported weights and message library |
| [versions/](versions/README.md) | The design history |

## Build and check everything

```bash
pip install -r requirements.txt
make all
```

This trains the model, runs the firmware tests, builds the CAD and renders, generates and verifies the PCB files.

![exploded](images/cad_exploded.png)
