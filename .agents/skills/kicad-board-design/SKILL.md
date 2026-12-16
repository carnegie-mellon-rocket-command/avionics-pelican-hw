---
name: kicad-board-design
description: Use when reviewing or editing KiCad schematics, PCB placement, constraints, or routing for hardware projects.
---

# KiCad board design

Use this skill for project-aware schematic and PCB work. Read the project floorplan and open-issue notes before moving parts or routing. Keep the user's current task boundary: a request to hold schematic cleanup means leave schematic files alone.

## Protect the working design

- Check for KiCad lock files before editing. If an editor may hold unsaved state, work on a complete scratch copy; do not overwrite the live board or project files.
- Avoid external edits to `.kicad_pro` while the project is open. KiCad can rewrite it from its in-memory copy. Change net classes in Board Setup, or edit the project only while closed and reopen it afterward.
- Keep temporary route experiments and generated reports outside production files. Record which file and constraints were tested.

## Schematic and library workflow

- Treat the root schematic and its hierarchical sheets as the electrical source. Export a netlist from the root sheet after edits; check the affected nets and PCB parity before declaring a change complete.
- For a no-connect change, remove the old wire/label connection and update the matching PCB pad net. For component removal, remove schematic symbols and attached wires, then remove the PCB footprint and verify the two endpoint nets remain distinct.
- In local libraries, schematic pin numbers must match physical footprint pad numbers. Verify symbol/footprint mapping and 3D model orientation against the source drawing.
- Preserve existing `${KIPRJMOD}` library-table conventions and part-local library structure.

Useful KiCad CLI checks:

```sh
kicad-cli sch export netlist pelican.kicad_sch -o /tmp/pelican.net
kicad-cli pcb export stats pelican.kicad_pcb -o /tmp/pelican-stats.txt
kicad-cli pcb export ipcd356 pelican.kicad_pcb -o /tmp/pelican.ipc
kicad-cli pcb drc --schematic-parity --format report -o /tmp/pelican-drc.txt pelican.kicad_pcb
```

Check exit status and inspect the report. A failed or aborted DRC is not a clean DRC. Use the PCB Editor DRC when the CLI cannot run reliably.

## Placement and routing

- Lock board outline, connectors, microphones, external LEDs, and mounting holes before moving flexible components. Use the stated board dimensions; compact only when the user wants a compact revision.
- Reserve escape corridors before filling them with slow nets or decouplers. Review actual pad access, layer changes, return paths, and fanout; a clean placement DRC does not prove routability.
- Choose layer stackup and impedance geometry with the fabricator before final high-speed routing. KiCad width/gap presets are placeholders until tied to stackup and impedance calculations.
- Route CSI, Ethernet, and USB as differential pairs with KiCad's pair router. Keep P/N together through fanout and layer changes; add nearby ground return vias when changing reference layers. Match length within each pair only, to its actual timing budget. Do not match TX to RX without a design requirement.
- Route power converter hot loops and feedback paths before filling remaining space with slow signals. Keep analog microphone paths away from switching nodes.
- Use temporary copies for route smoke tests. Count a route test complete only after actual copper tracks exist, pair constraints are checked, and DRC passes; pad-center distances and screenshots are only screening evidence.

## Pelican v2 context

Before work in this project, read `FLOORPLAN_v2.md`, `PROGRESS_v2.md`, and, for Ethernet, `PELICAN_POWER_PHY_REVIEW.md`. They record fixed geometry, preferred pair corridors, unresolved impedance/PHY checks, and current verification limits.

## Schematic cleanup style

- Draw local support parts as connected circuits. Use labels for distant or cross-sheet connections; preserve net scope and distinct power and ground nets.
- Match the user's existing capacitor style: place the reference above the capacitance value in two horizontal lines on the left or right of the symbol. Keep both clear of capacitor plates, pins, and wires. Reset field orientation after rotating or moving parts.
- Place the crystal reference above its value, both above and clear of the crystal symbol, pins, wires, and other text.
- Align nearby labels and parts. Merge power or ground symbols only when they represent the same net. Use concise functional section titles and retain notes explaining design choices.
- Export and visually inspect edited blocks at readable scale, including fields, labels, wires, junctions, and boxes. Compare root schematic net names and pin membership before and after. Run ERC and PCB parity when applicable.

### Pelican schematic arrangement preferences

- Keep a functional box compact around its actual circuit. Place related networks near the device they support instead of spreading them across the sheet.
- In the Ethernet section, place the four termination resistors directly below T801 and the two center-tap capacitors alongside them. Keep CT_RX and CT_TX electrically separate.
- Join adjacent connector ground pins to one ground symbol and adjacent pins of the same supply to a shared power symbol when this keeps the drawing clear. Keep USB shield and signal grounds distinct where the design does.
- Use short wire stubs and place signal labels close to the relevant pins. Align related labels and components. Preserve distinct USB D+ and D− connections and net names.
- Prefer concise section titles, such as `Ethernet to USB Bridge`; do not place generated explanatory text inside symbol graphics. Clear unwanted generated `Description` comments from symbol instances and project library symbols.

- Use the `VCC_3V3` power symbol for this rail; do not use global or local net labels in its place.
- Place functional section boxes side by side as peers. Do not nest one box inside another. Tighten each box around its contents and avoid overlap with other boxes.
- Put each net label at the nearest clear pin or junction. Shorten ordinary wire stubs consistently, and shorten shared rails around the actual branches. Leave enough space for labels, power symbols, and reference/value text to remain separate.
- For related stacked sections, align both box edges, use equal widths and consistent gaps, and match existing title capitalization, bolding, size, thickness, and inset. Inspect every section at readable scale for overlapping fields, symbols, wires, or placeholder question marks before reporting completion.
- Balance parts within each box, not only the outlines: use compact rows, center a lone lower circuit under the group, and keep related components close. Match equal-width box edges and use visually even spacing between boxes.
- Treat power-symbol grouping as a functional drawing decision. Separate VCC_3V3 symbols for independent resistor straps when joining their wires suggests an unintended functional relationship, even though the rail is common.
- Match field placement to the component and local example: the user's ferrite beads put the value above the reference, with both clear of the symbol; capacitor references remain above capacitance values.
