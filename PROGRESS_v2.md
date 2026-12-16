# Pelican v2 progress — 2026-12-14

Resumed Claude session `07c1f4f0-3d4e-4d43-a255-2d82d4faeac6`. This report supersedes its placement status and its claim that limiting the charger to 500mA makes total USB draw safe.

## Completed

- Preserved disk schematic cleanup. Replaced R202 with D201 (RB521S-30/C8523), cathode on switch raw node, anode on Q203 gate. Added Q205 (existing NDS7002A) and R221 (10k) so the battery-referenced switch node cannot feed an unpowered GPIO. R201 now pulls raw switch node to protected battery. GPIO SW_STAT_N is HIGH for switch closed and LOW for switch open; LOW is the asserted shutdown request. Firmware must use this polarity; PWR_HOLD behavior is unchanged. GPIO/boot/shutdown transients still require validation.
- BQ24074 EN1 now references VUSB rather than downstream switched VCC_3V3. EN2 remains pulled low: charger-only USB500 setting. This is NOT a total-board input limit.
- Synchronized all 226 schematic components to PCB (229 footprints including H1–H3), including renamed U301–U304, R604, R705, C503, Q801, and corrected C820. Removed old RJ45 parts. All schematic pad nets match PCB.
- Installed right-angle USB801 at left edge, mouth facing outward. Moved bridge ESD and selected bias/decoupling parts to front to clear the connector footprint and bottom pair-access area. These transitions need deliberate routing.
- U301 moved from (207,120.5) to (207,124.5) on bottom, with local support reworked. Board remains 38×64mm. USB701, MIPI_J401, MIC_M501, CN201, uSD_J601, both external LEDs, H1–H3 retain original position, rotation and side. No blind slot restored.
- Reworked EA3036C/DDR buck placement, moved charger near USB/battery connector, reorganized decoupling along actual power pins, shifted NAND right and DNP MaskROM jumper out of the supply-pin corridor. Removed 36 experimental copper items as authorized; no production routing added.
- Bridge USB/PHY net names now have _P/_N endings. Added USB/ETH netclass assignments and per-pair skew rules; retained bus aliases. Width/gap presets are NOT impedance signoff.
- Silkscreen view layers hidden in local project settings; artwork retained for final fabrication cleanup.

## Verification

KiCad 10.0.4: 0 ERC errors; 0 placement/copper DRC errors; 0 schematic parity issues. PCB still has 499 unconnected items. There are 49 silkscreen warnings, deferred as requested. ERC also retains legacy footprint-filter/library/model/pin warnings and seven unconnected-wire-endpoint warnings; zero errors is not a complete design signoff.

Independent assertion checks compare electrical connectivity before/after, ignoring only intended switch/EN1 edits and added parts. Fixed mechanical locations/sides/rotations and Edge.Cuts are unchanged. See `qa/resume-20261214/verification.json`, native reports, schematic PDF, and before-routing floorplan image.

Measured pad-center distances (not routed length or loop area):

| Item | Before (Claude review) | Current |
|---|---:|---:|
| DDR switch to L304 | 7.5mm | 2.0mm |
| 1.8V switch to L303 | 6.8mm | 2.9mm |
| 0.9V switch to L302 | — | 3.6mm |
| 3.3V switch to L301 | — | 2.3mm |
| SoC pin116 to grounded 0.9V decoupler | 5.4mm | 1.1mm |
| SoC pin53 to grounded 1.8V decoupler | 4.9mm | 2.1mm |
| SoC pin49 to grounded DDR decoupler | 4.2mm | 1.8mm |
| SoC pin61 to grounded 3.3V decoupler | 3.1mm | 2.1mm |

## Remaining electrical opens before fabrication

1. **Whole-board USB current budget — blocker.** VUSB feeds both BQ24074 IN and TPS2116 VIN1. TPS2116 then powers boost/system directly, bypassing charger's 500mA setting. Choose a shared-input current-management architecture and valid USB source/current policy, with battery supplementation and soft-off behavior considered together. Do not wire charger OUT into mux blindly: OUT can remain battery-backed and defeat Q203 soft-off. The board can also remain USB-powered after PWR_HOLD releases; define intended firmware behavior. Default USB current before enumeration and Type-C advertised current must be respected, not assumed from Rd resistors.
2. **RV1106–LAN9500A PHY link — signoff still open.** Single transformer and auto-MDIX retained. Auto-MDIX addresses pair mapping, not analog compatibility. Close RV1106 PHY bias/termination/common-mode and HX1188NL winding/CMC/pinout against authoritative references before tapeout. Do not treat two transformers as an unvalidated fallback. LAN9500A datasheet confirms PHY_SEL internal pulldown selects internal PHY, and VBUS_DET is IS_5V (5.5V input range); those two earlier review suspicions are not defects by themselves. Full link and footprint signoff was not established in this resume.
3. **Charger TMR policy.** Still grounded, which disables safety timers. Claude asked about changing it; no decision was recorded. Select safe charging/timer policy together with power redesign.
4. **Firmware integration.** SW_STAT_N polarity inverted by isolation stage. BRIDGE_RST (SoC GPIO1_D2/pin86) drives Q801; verify boot defaults and reset sequencing. No firmware changed or hardware tested here.
5. **Assembly/DFM.** Land-pattern/part-number cross-check, panel rails/fiducials and 38×64mm Standard PCBA panelization remain. No fresh stock/temperature qualification audit. HX1188NL model absent; `pelican.step` was regenerated after assigning supplier models. Older QA renders are stale; the new assembly still needs enclosure and mechanical fit signoff.

## Floorplan and routing intentions

This is a less obstructed placement baseline, not an optimality proof or routed board. Use existing outline for access and return paths; defer compaction to v3.

- Route CSI escape first: SoC west-upper bank sits below camera connector after 4mm shift. Stagger standard through-via escapes where required; no via-in-pad/blind-via assumption. Check three pairs as a group for polarity, crossings, tuning space and reference continuity before filling the corridor with slow nets.
- Reserve bottom-side left corridor for SoC Ethernet bank to transformer. Keep CSI fanout local near camera so it does not consume the long Ethernet lane. Bridge-to-transformer pinout crossings need explicit layer-hop planning; match within each pair, not TX versus RX.
- Plan both USB paths, including duplicate Type-C A/B pad joins. Bridge ESD is on front, connector/bridge on bottom: budget paired signal vias and adjacent return vias. Keep ESD at cable entry and avoid long protection stubs. Reconsider local orientation if trial pair routes show a crossing can be eliminated.
- Retain continuous ground under high-speed routes; choose actual stackup and 90Ω USB/100Ω CSI/Ethernet geometry with fab before routing. Current width/gap presets are placeholders. Do not route over a shield-ground split. GNDUSB should cover shield only; no split zone exists yet in this unrouted board.
- Route converter input/switch/output loops before slow signals. Longest switch-to-inductor span remains 3.6mm; one VIN-to-cap span is 2.8mm. Improve actual copper loop area and feedback routing, moving local passives if needed. Do not regard spacing DRC alone as power-layout approval.
- Mic C502-to-SoC analog run remains long (~34mm). Reserve quiet path, ground reference/guarding and separation from boost/charger switching. Finish GPIO, SD, reset/debug and power distribution after critical escapes.
- Add thermal/GND vias and copper zones, refill, rerun full DRC. Silkscreen and current assembly exports are final pre-fabrication steps.

No automatic routing, transient simulation, signal-integrity/power-integrity or assembled-hardware validation performed.

2026-12-14 follow-up: SW_STAT_N naming and software-facing requirements are documented in [PELICAN_SW_INTERFACE.md](PELICAN_SW_INTERFACE.md). Supplier models added/restored for U301, U302, U304, RTC_Y302, USB801 and XFMR_T801. Older 3D audits and QA renders remain stale; refer to `qa/followup-models`. Mechanical placement and board fit remain unverified.


2026-12-15 follow-up: C820 was removed outright from Ethernet schematic and PCB; CT_RX and CT_TX remain separate, each with its own 10nF bypass. Public datasheet fetch confirmed HX1188NL Rev A 1:1 ±2%, 100Ω output, ≤1dB insertion loss from 1–100MHz and ≤3dB at 125MHz. RV1106 datasheet still lacks PHY analog limits. See updated `PELICAN_POWER_PHY_REVIEW.md`. `FLOORPLAN_v2.md` now records Ethernet pad-center airwire lower bounds and a route smoke-test sequence. No production tracks were added; live differential-pair routeability remains untested.


## 2026-12-15 LED placement

Moved CAM_LED401 and BAT_LED201 above main USB701 as a centered pair. Kept footprints, references, rotations, and nets. PCB-only change; schematic untouched. Verify mechanical and opposite-side clearance during KiCad layout review.


## 2026-12-15 ID-matched LED placement

Corrected the prior close-spaced placement to match `avionics-pelican-id/27PELICAN/27PELICAN-PCB-FRONT.DXF`: CAM_LED401 at (195, 92.5)mm and BAT_LED201 at (223, 92.5)mm. Removed both footprint locks so KiCad can select the LEDs. Moved Q401, Q202, R217, and R206 to clear footprint courtyards. Pad nets and schematic remain unchanged.
