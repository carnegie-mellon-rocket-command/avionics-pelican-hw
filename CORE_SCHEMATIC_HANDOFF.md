# Pelican v2 Core schematic cleanup handoff

Last updated 2026-12-15. This is a handoff for the next Codex or Claude session. The user asked for Core schematic cleanup, but requested this handoff instead because the conversation was running out of tokens. **Core cleanup is the next task; it has not been completed.**

## Working project and state

- Work in `/Users/rahimmalik/Developer/CMRC/avionics-pelican-hw-2`, not the sibling `avionics-pelican-hw`. The active root schematic is `pelican.kicad_sch`; the target sheet is `schematics/core_pelican.kicad_sch`.
- The user explicitly wants edits made in `hw-2` directly. They asked for and received a Git checkpoint before cleanup: root commit `6b52c1e`. The project contains substantial intentional uncommitted changes since then, including the user's own schematic and symbol edits. Do not reset, overwrite, or replace those changes with a stale snapshot.
- The KiCad schematic editor may be open. Read the latest saved files before each change and avoid overwriting newer user work. The user explicitly prefers direct project edits over leaving work only in a scratch copy. Coordinate reloads carefully: saving an older in-memory sheet can overwrite external edits. Do not tell the user to discard unsaved work.
- `~pelican.kicad_sch.lck` existed when this handoff was written. Its existence does not prove whether the editor has unsaved changes.
- Core schematic descriptions were cleared project-wide at the user's request. Do not reintroduce generated symbol descriptions or explanatory text in symbol graphics. Project-local library descriptions were cleared too. Generators can restore old text and overwrite hand edits if run; do not regenerate a sheet without a careful review.
- The local shared skill is `.agents/skills/kicad-board-design/SKILL.md`; Claude's `.claude/skills/kicad-board-design` links to it. Read it and the current sheet before editing. `FLOORPLAN_v2.md`, `PROGRESS_v2.md`, `PELICAN_POWER_PHY_REVIEW.md`, and `SKIMMER_INTERFACE.md` have relevant background, but older progress and placement entries are historical and can be stale.

## What the user means by cleanup

Use the user's latest saved Ethernet sheet as the visual reference. The user corrected several earlier agent attempts; do not treat basic netlist equivalence as proof of good visual cleanup.

- Show local functional relationships as circuits with actual wires where clear. Group support components near the circuit they serve. Keep separate logical circuits readable even if their rails are electrically common.
- Shorten wire stubs and place labels immediately beside the relevant pin or junction. Use labels for genuinely distant and cross-sheet connections. Avoid text on wires, pins, junctions, symbols, other fields, or box borders.
- Use power symbols for `VCC_3V3` instead of net labels. The user sometimes prefers separate 3.3V power symbols for independent resistor straps rather than a shared wire that suggests a functional relationship. Only combine symbols when the drawing benefits and the nets really are the same.
- Preserve distinct rails, ground nets, differential-pair polarity and names, power flags where genuinely needed, no-connect markers, DNP attributes, and hardware intent. Never join center taps or merge analog, shield, or power nets merely to tidy a drawing.
- Keep boxes as peers, never nested. Align box edges and give related boxes consistent width and gaps when appropriate. Tighten boxes around content; balance and center the content inside. A lone lower circuit can sit centered under its row. The user prefers usable whitespace, not long empty runs.
- Match the user's title capitalization, bolding, font size, thickness, and inset. Use concise titles. Remove redundant comments; retain genuinely useful design information in appropriate documentation.
- For capacitors, place the reference above the capacitance value, both horizontal on the left or right of the symbol. Ferrite beads may use value above reference, as in the user's Ethernet edits. For ICs and crystals, put reference and value clear of the symbol and pins. Inspect every block at readable scale and fix overlaps, vertical text, question marks, and clipped objects.
- User accepts ignoring silkscreen warnings until final fabrication cleanup. That does not excuse schematic electrical or visual issues.

## Core sheet: starting points

Export the current root schematic to PDF and examine the Core sheet visually, including at high zoom. Do not rely on this list as a substitute for inspection:

1. **Buck Converters:** U302 EA3036C and U303 TLV62569. Bring the supporting inductors, feedback networks, and input/output capacitors into clear functional circuits. Preserve rail names and the actual feedback and enable topology; there are multiple rails and switch nodes.
2. **24 MHz Oscillator:** draw XTAL_Y301, R308/R309, C304/C305, and ground as the actual connected crystal network where feasible. Keep the series resistor and load-capacitor nets distinct; use the existing exported netlist to identify their exact connections rather than inferring from layout.
3. **RTC Supply:** group the diode, supply filter and capacitor clearly. RTC_Y302 and C306/C307 are DNP; preserve that status and the intended RTC net distinctions. Do not turn optional RTC parts into fitted parts.
4. **SPI NAND FLASH:** connect the clock resistor, pull-ups and decoupling visually to their corresponding U304 pins where clear. Preserve the DNP MaskROM jumper and all FSPI net membership.
5. **References and decoupling:** align capacitor fields horizontally and group each distinct rail. The `VDD_ARM`/`VDD_0V9` zero-ohm link is a real component; preserve the separation across it. Keep functional power symbols and ground return connections correct.
6. **SoC units, GPIO, reset, program, debug:** clean labels, wire stubs, boxes and text using the user's examples. Preserve multi-unit U301 references and pin numbers, existing global/hierarchical labels and bus entries, no-connects, and DNP testpoints. Do not mistake separate U301 units for separate physical ICs.

Work block by block. Make complete, readable edits; use available sheet space and adjust peer boxes as needed. Review the whole sheet after local changes for overlaps and alignment. Use the actual current sheet as the source of truth, including any more recent user edits.

## Electrical checks and important observations

- Before edits, export a netlist from the root schematic and retain it outside the project. After each coherent block or pass, compare **both net names and component-reference/pin membership** against the baseline. Review deliberate renames separately; graphical movement and removal of labels must not change connectivity.
- Run ERC on the root schematic and compare findings against a fresh baseline. At the last Power-box cleanup, ERC produced 0 errors and 207 warnings; this is historical, not a claim about the next session. Inspect new errors and warnings rather than relying only on totals.
- In the Power sheet, the existing `VBAT_PROT` labels are required in the saved circuit. An attempt to replace them with the existing `power:VOUT` symbol split R201 pin 2 from the Q202/Q203/R204 net in the exported netlist. That attempt was reverted; the labels were restored and the final 215 net memberships and names matched the pre-edit baseline. Do not assume a value displayed on a power symbol guarantees the intended net; verify exported connectivity.
- The last Power-sheet Battery Supply pass cleaned D201/Q203/Q205 fields, signal labels, and placement. The user authorized working in that Power box; their immediate next requested work is the Core sheet. A review PDF from that pass was `/private/tmp/pelican-battery-final.pdf` page 2; `/private/tmp` artifacts are temporary.
- Project PCB resynchronization is explicitly deferred by the user. The Ethernet bridge is `U801` in the schematic while the PCB has `BRIDGE_U801`; there may be other outstanding differences. Do not claim schematic parity. When the user asks to resync, reconcile references and names carefully, preserve placement and user work, and check pad-to-net parity.
- KiCad CLI `pcb drc --schematic-parity` previously aborted with exit 134, including on a scratch copy. A crash is not a passing check. Use PCB Editor DRC or repair the CLI environment before claiming DRC/parity success.
- After visual schematic changes, export a current PDF and inspect every edited block at readable scale, plus the whole sheet. Do not rely on a single full-page thumbnail. Check section bounds, title style, text alignment, wire stubs, junctions, question marks, and functional relationships. Share a review artifact only if useful; changes belong in `hw-2`.

## Remaining project context

The board is not routed or ready for fabrication. Differential-pair routability, stackup/impedance, copper returns and post-route checks remain open. The RV1106–LAN9500A analog PHY margin is unverified; see `PELICAN_POWER_PHY_REVIEW.md`. Prior user decisions accepted the existing USB current approach for charging/file access and selected floating the charger timer pin. Do not reopen those decisions without new evidence or a user request. These are background items; focus the next session on the Core schematic cleanup unless the user redirects it.
