# Pelican v2 floorplan and routing handoff

Updated 2026-12-15. This note is shared context for Codex and Claude. It describes the current 38×64mm placement and a routing pre-screen; it does not claim a routed or fabrication-ready board. Schematic cleanup is paused at the user's direction.

## Placement baseline

- Keep the 38×64mm outline. V2 uses the area for escape and return paths; V3 may pursue compaction.
- RV1106 U301 is on B.Cu at (207,124.5), rotation −90°. This is 4mm lower than the earlier placement to open the CSI connector region. Keep local support near the relevant SoC pins; avoid moving the SoC back into the MIPI connector overlap.
- Preserve positions, sides, and rotations of USB701, MIPI_J401, MIC_M501, CN201, uSD_J601, J801, BAT_LED201, CAM_LED401, and H1–H3 unless a mechanical review explicitly changes them.
- USB801 is a right-angle receptacle at the left edge, facing outward. BRIDGE_U801, its ESD, and HX1188NLT T801 occupy the upper board region; bridge support parts are split across sides to clear connector bodies and signal access.
- Keep flexible components movable for routing. Do not treat this v2 placement as proven optimal. Do not compact the design while checking v2 routability.

## Differential-pair routing pre-screen

I exported the current board's IPC-D-356 pad data and measured pad-center straight-line distances for the eight Ethernet signal connections. All SoC, bridge, and transformer endpoints are on the same backside copper side, so these connections do not inherently need layer-change vias. These are airwire lower bounds, not routed lengths or proof that corridors are clear.

| Pair | N lower bound | P lower bound | Difference |
|---|---:|---:|---:|
| RV1106 ETH_RX | 23.94mm | 24.28mm | 0.34mm |
| RV1106 ETH_TX | 22.70mm | 22.36mm | 0.34mm |
| LAN9500A LAN_TX | 8.21mm | 10.35mm | 2.14mm |
| LAN9500A LAN_RX | 7.87mm | 8.42mm | 0.55mm |

Pad order does not show an unavoidable P/N crossover. LAN_TX has 2.14mm direct-distance mismatch, so its shorter leg will need a small routing adjustment if the final pair skew budget is tighter than that. Tune only after both legs have obstacle-avoiding routes. Current KiCad presets are ETH 0.20mm width/0.20mm gap, USB 0.20mm/0.15mm, and CSI 0.15mm/0.15mm; none is tied to a signed-off stackup or impedance calculation.

The board currently has no production copper routing. Therefore the pair corridors have **not** passed an interactive route or DRC test. The current CLI DRC command aborted with exit 134 on both the project board and an isolated copy; no DRC result was produced. `pcb export stats` and IPC-D-356 export do work. Use PCB Editor DRC for the actual smoke test, or fix the CLI runtime before treating batch DRC as evidence.

## Fast KiCad route smoke test

1. Open a full scratch copy with the same project settings, net classes, design rules, and libraries. Leave the production board untouched.
2. Route the three CSI pairs from U301 to MIPI_J401 first, preserving the camera escape corridor.
3. Route all four Ethernet pairs: U301 to T801 and BRIDGE_U801 to T801. Use KiCad’s differential-pair router (default hotkey `6`), then inspect pad escapes and the shared corridor around SoC support parts. Check whether each pair can stay on B.Cu; add paired signal vias and nearby ground return vias only where needed.
4. Test both USB paths, including ESD transitions and return paths.
5. Refill zones and run live DRC. Check pair gap, pair skew, clearance, unrouted count, and copper return continuity. Save the smoke-test board, DRC report, and a layer view in `qa/route-smoke/`; do not copy experimental tracks into the production board until reviewed.
6. If pair routing fails, first adjust flexible BRIDGE_U801/T801/support-part placement to remove crossings or blocked escapes. Keep mechanical anchors fixed. Move U301 only if those local adjustments fail; recheck CSI and its support after any SoC move.

## Routing priorities and rules

- Route CSI escapes as a group near the camera connector; preserve the long Ethernet lane. Check pair polarity, crossings, skew, fanout, and reference continuity before filling the corridor.
- Reserve the left/backside corridor from U301's Ethernet bank to T801. Route bridge-to-transformer pairs locally and plan any layer transitions as a paired event.
- Route the bridge USB pair to USB801 with ESD at the connector entry. The bridge and connector/ESD are on different sides; budget paired signal vias and adjacent return vias. Keep USB stubs short.
- Route converter input, switch, and output loops before slow signals. Minimize loop area and keep feedback sensing away from switch nodes. Preserve a quiet microphone path.
- Current KiCad pair width/gap presets are not impedance signoff. Obtain stackup and controlled-impedance geometry from the board fabricator before production routing; retain continuous reference copper beneath high-speed paths.
- Match P/N within each pair only. Do not tune different pairs against each other unless a protocol requirement calls for it.
- Add thermal/ground vias, refill zones, then run full DRC/DFM after routing. Silkscreen cleanup stays last before fabrication.

## Current unresolved items

- PHY analog margin remains unverified: public RV1106 documentation gives no transmit amplitude or receiver sensitivity. See `PELICAN_POWER_PHY_REVIEW.md`.
- Board stackup and impedance geometry are not finalized.
- Production differential-pair routing, return paths, copper zones, thermal vias, and post-route DRC remain outstanding.
- Current board remains a floorplan baseline, not proof of routability.


## LED placement update — 2026-12-15

Matched LED positions to the front view in `avionics-pelican-id/27PELICAN/27PELICAN-PCB-FRONT.DXF`. The 38×64mm board outline maps with `PCB x = 190 + DXF x` and `PCB y = 74.5 − DXF y`. CAM_LED401 is at (195, 92.5)mm; BAT_LED201 is at (223, 92.5)mm. Both LED footprints are unlocked for GUI selection. Moved Q401 to (192.9, 96.8)mm, Q202 to (225.5, 96.2)mm, R217 to (220, 100)mm, and R206 to (221.8, 89.4)mm to clear same-side footprint courtyards. References, rotations, and pad nets remain unchanged. Schematic remains unchanged. Check enclosure fit and routing after reloading the board. No production tracks are saved in the PCB file.
