# Design history

Each iteration, in order. The current design is **v3**.

| Version | Date | What changed | Where |
|---|---|---|---|
| **v0 Idea** | 2024-10-09 | First requirements: a wrist wearable that estimates emotional state from pulse, breathing and skin signals, and shows a short supportive message. Wishlist of sensors and parts. | [v0-idea](v0-idea/README.md) |
| **v1a Architecture draft** | 2024-10-24 | Design Architecture document, draft 1: functional description, size limits, battery and connector choices. Most sections still TBD. | [v1a-architecture-draft](v1a-architecture-draft/README.md) |
| **v1b Breadboard prototype** | 2024-12-06 | First working prototype on a breadboard with an NXP development board, a round display and sensor breakouts. Arduino firmware. | [v1-breadboard](v1-breadboard/README.md) |
| **v2 Design revision** | 2025-02 | Requirements rewritten as testable "must/will" statements, problem statement added, tunable baseline and phone notifications required, NPU processor required, custom PCB planned. | [v2-design-revision](v2-design-revision/README.md) |
| **v3 Custom hardware** | 2026-12 | Everything in this repo: enclosure CAD, mock custom PCB, portable firmware core with tests, trained model, corrections to earlier errors. | [../README.md](../README.md) |

The errors found while moving from v2 to v3 are listed in [../docs/corrections.md](../docs/corrections.md).
