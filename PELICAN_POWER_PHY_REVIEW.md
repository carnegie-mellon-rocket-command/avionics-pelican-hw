# Pelican v2: USB-current estimate and PHY-link review

2026-12-14. This is a design review and scenario estimate, not a power measurement, electrical simulation, or fabrication signoff. USB-current policy and charger timer remain open. Charging is ground-only; production USB mode is intended for file access and charging rather than camera recording. Firmware and startup handling for that policy remain to be designed.

## USB input estimate

VUSB branches to the BQ24074 IN and, separately, TPS2116 VIN1 and TPS61023 boost/system. BQ24074 EN2=0, EN1=1 selects USB500; TI specifies its maximum IN current 450mA minimum, 475mA typical, 500mA maximum. This applies only to the charger's IN branch. Total USB input is charger current plus system input current. Charge current falls when the battery is full or charging is disabled. Source/cable and input-limiting behavior affect both branches.

A Luckfox forum search result reports Pico Max 0.11W in sleep (22mA at 5V). The source page returned HTTP 403 during this review, so the quoted operating details and measurement cannot be independently checked. Sleep power is not a file-transfer or boot measurement. No validated active Core1106/Pico Max power figure was established.

Illustrative calculation (not a measured or guaranteed range): assume 0.3–1.0W for RV1106, RAM and supporting regulators while running without video, 0.05–0.5W for microSD/file-access load, 0.15–0.37W for the LAN9500A/PHY and 0.05–0.2W for remaining loads. This is 0.55–2.07W. At 5V and an assumed 80% overall upstream efficiency, system input is 0.14–0.52A. With active charging at 0.45–0.50A, total is roughly 0.59–1.02A. The 0.3–1.0W SoC and other ranges are engineering placeholders, not datasheet bounds; boot, flash writes, SD cards, camera/bridge state and converter efficiency can exceed them.

As one published anchor, Microchip LAN9500A datasheet DS00001875C Table 8-9 reports 0.228W device-only and 0.367W including Ethernet components typical at 100BASE-TX full-duplex/USB high speed. Standby behavior depends on VBUS_DET, power straps, firmware and link state; do not assume the bridge is powered down in USB file mode. The TPS61023 is a boost converter and USB can drive system independently of charger. See TI BQ24074 datasheet sections 7.2 and 9.3.5 and TPS61023 datasheet.

Consequence: 500mA active charging plus any system current exceeds a 500mA total budget, including before considering tolerance. A known 1.5A Type-C source looks plausible under the hypothetical example, but is not proven: default-current advertisements, USB host configuration, transients and tolerance still matter. A 3A-rated source/cable provides more practical headroom, but a source rating alone does not validate USB compliance, electrical transients or board power ratings. Measure the old Core1106 board if available, using the same USB file transfer, charger and camera-off conditions. Measure VBUS input at boot, enumeration, file transfer, insert/remove transitions and active/near-complete charging. A future custom board also needs measurement.

## PHY link, as actually netlisted

Sources checked: Rockchip RV1106 datasheet rev 2.2 (Ethernet feature and QFN pin table), Luckfox Core1106/Pico Ethernet reference schematic, Microchip LAN950x datasheet DS00001875C Figure 1-1, sections 3 and 5.6, Pulse HX1188NL rev A sheet 2, and exported current KiCad netlist.

HX1188NL has two independent 1:1 transformers. Pulse Rev A specifies 1.00 ±2% turns ratio, 100Ω output impedance, insertion loss ≤1dB from 1–100MHz and ≤3dB at 125MHz. Its common-mode chokes are on the media-side windings. Pin pairs are 1–3 to 16–14 and 6–8 to 11–9; center taps are 2/15 and 7/10. These bounds characterize the transformer, not the two PHYs’ link margin.

| Direction | LAN9500A | HX1188NL | RV1106 |
|---|---|---|---|
| LAN TX to RV RX + | pin 3 TXP | 1 to 16 | pin 98 RXP |
| LAN TX to RV RX − | pin 2 TXN | 3 to 14 | pin 97 RXN |
| RV TX to LAN RX + | pin 6 RXP | 6 to 11 | pin 100 TXP |
| RV TX to LAN RX − | pin 5 RXN | 8 to 9 | pin 99 TXN |

Checks supported by sources:

- TX/RX crossover and polarity agree with HX1188NL winding diagram. Ideal 1:1 winding reflects 100Ω differential as approximately 100Ω; with RV receiver termination assumed near 100Ω, a nominal LAN transmitter signal is not inherently attenuated 2:1. Termination tolerances and real transmitter behavior remain outside this ideal model; transformer loss is bounded by the Pulse datasheet above.
- LAN-side center taps 2 and 7 connect to its filtered 3.3V analog rail, and four 49.9Ω resistors connect the four PHY signals to that rail. This matches LAN9500A Figure 1-1 for LAN9500A. R810 12k matches its EXRES requirement.
- RV-side center taps 10 and 15 each use 10nF to local GND, as in the Luckfox RV1106 reference. Their positions in this design are on the media side of HX1188NL; Luckfox shows RV PHY on the chip side of an RJ45 magnetics module. A drawing for each end alone does not prove the combined channel.
- Removed C820 (1nF) from schematic and PCB. RV-side center taps remain separately bypassed by C818/C819 (10nF each) to GND, matching the Luckfox reference arrangement.
- LAN PHY_SEL pin 34 has internal pulldown selecting internal PHY. AUTOMDIX_EN has a 10k pull-up; PWR_SEL is pulled high for self-powered. Auto-MDIX may alter crossover at startup and needs verification together with negotiated mode and Skimmer initialization; it does not certify analog performance.

Limits: RV1106 public datasheet available here identifies the PHY and pins but provides no quantitative PHY output amplitude, common-mode range, receive sensitivity, or termination specification. Therefore this review cannot calculate a worst-case channel margin or certify compatibility. CMC insertion/asymmetry, DC bias with both PHYs powered or unpowered, short-channel receiver tolerance, differential return loss, transient behavior, and simultaneous power sequencing remain unverified. Obtain an official RV1106 PHY hardware guide/reference or Rockchip/Luckfox confirmation for this exact topology, and appropriate models/specifications for transient and AC analysis. Test link establishment at 10/100, both directions, power cycling, cable/USB connection states and BER/throughput on prototype. Do not claim that a second transformer automatically fixes the interface without designing both sides' terminations.

Practical pre-layout decision: retain the interface as a promising but unqualified prototype topology; seek Rockchip/Luckfox confirmation of the transformer-side placement before locking layout. Hardware validation remains necessary. User has not requested routing.

## Sources

- TI BQ24074 datasheet: https://www.ti.com/lit/gpn/bq24074
- TI TPS61023 datasheet: https://www.ti.com/lit/gpn/tps61023
- Microchip LAN950x datasheet DS00001875C: https://ww1.microchip.com/downloads/en/DeviceDoc/00001875C.pdf
- Rockchip RV1106 datasheet rev 2.2: https://github.com/LuckfoxTECH/Luckfox-Pico-docs/raw/main/Docs/datasheets/Rockchip_RV1106_Datasheet_V2.2-20260602.pdf
- Pulse HX1188NL Rev A datasheet: https://datasheet.lcsc.com/datasheet/pdf/c42b3e106a194d72b9aed23671565995.pdf?productCode=C9363; LCSC listing: https://lcsc.com/product-detail/RJ45-Transformer_HX1188NLT_C9363.html
- Luckfox Pico Max product info: https://wiki.luckfox.com/Luckfox-Pico-Pro-Max
- Indexed Luckfox power discussion (direct access returned 403): https://forums.luckfox.com/viewtopic.php?t=1822
