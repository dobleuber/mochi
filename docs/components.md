# Every component: what holds it, where its size comes from, and whether we have it

Checked one by one on 2026-12-30. **Size**: *measured* (by the owner, or a test print that fitted), *document* (maker's or shop's), *estimated*.

| Component | Have it | What holds it | Size |
|-----------|---------|---------------|------|
| N20 motors (2) | yes | cradle, step behind it and clamp with two M2 screws | measured: length 2 of the motor test |
| Wheels and tires | printed | press fit on the motor's D shaft | document; its grip has not been confirmed |
| Ball casters (2) | yes | click pocket in the floor | measured, the click tested |
| 2 x 18650 holder | yes | two M2 screws into printed nuts in the shelf | measured |
| 18650 cells | not confirmed | their holder | document |
| 2S BMS | **no** | trapped between the shelf and the holder, in tape: 45 x 34 x 5 mm free | estimated |
| 5 V regulators, Mini560 (2) | yes | each on four posts, between six stops, under the shelf | document (shop PO142: 29 x 18 x 5.5 mm) |
| Switch | a push button, model not confirmed: must latch and carry the current | its own nut, in a 12 mm hole that is closed until drilled | estimated |
| VL53L0X, black VL53LXX-V2 board | yes | two M2.5 x 6 screws through its ears, on the front wall | document (shop SE216: 25 x 10.5 mm); holes and chip read off a photo, +-0.5 mm |
| TCRT5000 edge sensors (2) | **no** | pushed into a pocket in the floor, closed underneath until cut open | document (Vishay: 10.2 x 5.8 x 7 mm) |
| Displays (2) | yes | three M3 screws each | document and photos, fitted in a test print |
| Camera v1 | yes | four M2 screws | measured, printed and fitted |
| MAX9814 microphone | yes | capsule in its sleeve, a drop of glue on the board | measured in a test print |
| Speaker | yes | cup with a bead of silicone | measured |
| Pico | yes | pressed into its carrier, two M2.5 screws | document, fitted in a test print |
| Raspberry Pi 4 | yes | four M2.5 screws on the tray | document |
| Crickit | yes | the Pi's 40-pin header only | connectors read off a photo; 11 mm between the boards is estimated, and the model also fits with 9 |
| Servo | yes | cradle with two M2 screws | measured in a test print |
| Magnets | yes | glued in pockets | measured, tested |
| Cables and bare plugs | made while wiring | tie slots in the tray | estimated |
| 5.5 x 2.1 mm round plug, loose | yes, several adapters | the Crickit's jack | standard size |
| TB6612FNG motor driver | yes | not used: the Crickit drives both motors | |

- **Without the edge sensors Mochi does not see the edge of the table.** Keep it on the floor, or within reach, and do not let the software count on them.
- **Without the BMS the 18650 cells stay out.** It runs from the wall adapter or a power bank ([wiring](wiring.md#without-the-bms-for-now)).
- The two regulators and the switch only work with the battery.
