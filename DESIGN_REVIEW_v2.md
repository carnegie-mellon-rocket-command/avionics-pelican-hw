> 2026-12-14 resume: current status and corrected USB-current/PHY caveats are in [PROGRESS_v2.md](PROGRESS_v2.md). Historical findings below do not establish tapeout readiness.

# Pelican v2 (discrete RV1106G3) - schematic design review

Scope: `schematics/core_pelican.kicad_sch` (rebuilt). All other sheets are unchanged from v1 and were only checked for how
they interact with the new Core page. Sources: Rockchip RV1106 datasheet Rev 2.2 (pin table, power ratings), Luckfox
Core1106 schematic (reference design this page is derived from), EA3036C and TLV62569 datasheets.

## Fixed during the review
| # | Finding | Fix |
|---|---------|-----|
| F1 | `VDD_ARM` (CPU_DVDD, pin 115) had **no source**. Luckfox bridges it from `VDD_0V9` through 0R (R10). | Added R328 0R `VDD_0V9`->`VDD_ARM` (LCSC C17168). Remove it only if the CPU rail is ever fed separately. |

## Verified OK
- Every power net has a source: 3V3/0V9/1V8 from EA3036C, `VCC_DDR` from TLV62569, filtered analog rails from ferrite/1R, `VCC_5V0` from the Power sheet boost.
- EA3036C wiring: EN1/EN2/EN3 -> 3V3/0V9/1V8 channels, LX/FB pairs, 1uH, dividers give 3.25 V / 0.88 V / 1.80 V (same as Luckfox).
- TLV62569: pins EN1 GND2 SW3 VIN4 FB5 (SOT-23-5, datasheet); 127K/100K -> 1.36 V; 1uH + 22uF is TI's recommended pairing.
- Decoupling counts match the Luckfox reference (0V9 x8, ARM x3, DDR x4+3, 1V8, per-VCCIO 100nF, RTC 1uF, CODEC 10uF+100nF).
- Voltage domains: SARADC pins (`RECOVERY`, `VBAT_SNS`) are 1.8 V only - RECOVERY pulls up to 1V8, VBAT_SNS divider 200K/100K gives 1.4 V at 4.2 V. Camera control pins are VCCIO7 (1.8 V) with 1V8 pull-ups. All other GPIO groups are tied to 3.3 V.
- RTC diode orientation (anode `VCC_3V3`, cathode `VCC_3V3_RTC`).
- Netlist: every v1 non-SoC net is unchanged; every v1 signal lands on the correct RV1106 pin.

## Open items (most important first)
1. **MaskROM / recovery access (medium-high).** v1 had eMMC; v2 boots from SPI NAND. A blank or corrupted NAND still falls back to USB download via BootROM, but there is no strap to *force* MaskROM on a flash that boots garbage. Add a 2-pad jumper/test pad from `FSPI_D0` (or `FSPI_CLK`) to GND near the flash.
2. **NAND choice (medium).** W25N01GV (128 MB) is a common Rockchip-supported SPI NAND but I have not verified it on Rockchip's list for RV1106; 128 MB is also far smaller than the Core1106's 8 GB eMMC (fine for OS, footage goes to SD). Winbond datasheet: check whether IO2/IO3 (/WP, /HOLD) need external pull-ups to 3V3 when not in quad mode; add 10K if so.
3. **Buck margin (medium).** EA3036C is rated 1 A continuous per channel; Luckfox annotates 1.6 A peak on 0V9. Fine for steady recording but verify under NPU/ISP load. Total dissipation limit is 1.87 W.
4. **Inductor (medium).** FHD4020S-1R0MT Isat/DCR not verified against 1.6 A peak + ripple. It is also 4x4 mm x 4 - a lot of area; a 2520 1uH with >=2.5 A Isat is a smaller option.
5. **RTC has no backup source (low).** `VCC_3V3_RTC` only comes from `VCC_3V3` via the diode, so the clock resets at power-off. Add a supercap/coin-cell footprint if timestamps matter.
6. **Power sequencing (low, matches reference).** DDR buck enables at VIN, 0V9 immediately, 1V8 (100K/100nF) then 3V3 (200K/100nF) are RC delayed. `nPOR` is pulled to `VCC_3V3` itself, so reset releases after 3V3 is up. Not simulated.
7. **`USB_DET` level (low).** 100K/200K from VUSB gives ~3.33 V on USB_VBUSDET (USB_AVDD3V3 domain, 3.3 V). Within range but close; a 100K/220K would give more margin. v1 behaviour, unchanged.
8. **Mic (low).** `MIC0_N` is tied to GND at the pin as in v1 (single-ended); codec pins MIC1N/MIC1P/LINEOUT are no-connect.
9. **Cost (info).** About 16 parts are JLCPCB *Extended* ($3 setup each) incl. the RV1106G3 (about $20-25), EA3036C, NAND, TLV62569, inductor, ferrite beads, crystals. RV1106G3 is Standard-assembly only.
10. **Footprints to verify before layout:** generated `QFN-128-1EP_12.3x12.3mm_P0.35mm` (pad 0.2x0.85, EP 6.8 sq + 9 paste apertures) against the datasheet drawing and JLCPCB mask-dam rules at 0.35 mm pitch; EA3036C QFN-20 3x3 0.4 mm pitch EP 1.65 sq (datasheet: D1/E1 1.55-1.75).

## Layout notes carried into the PCB task
- RV1106 is a QFN (not BGA): perimeter fanout on F.Cu with 0.127 mm traces is possible; exposed pad needs a via array to GND.
- Keep decoupling per pin group tight (0V9 on pins 10, 51, 54, 55, 67, 71, 82, 103, 116; ARM 115; DDR 49/50/56; 3V3 13/43/61/81/88/108/28/101).
- Crystal, MIPI CSI pairs (100 ohm diff), USB 90 ohm, ETH pairs and DDR rail loop need care; buck hot loops (VIN cap - IC - inductor) short.
