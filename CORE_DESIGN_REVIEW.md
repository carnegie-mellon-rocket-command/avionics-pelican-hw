# Core sheet design review vs Luckfox Core1106

2026-12-15. v2 Core is meant to replace the Luckfox Core1106 SoM with a bare RV1106G3. This compares `schematics/core_pelican.kicad_sch` against the Core1106 schematic (Luckfox-Pico-docs `Hardware/Schematic/Core1106.pdf`, 3 pages) and the Pico Pro Max schematic.

## Matches Core1106 (checked against the PDF)

- **Enable sequencing:** EN1 (3V3) R36 200K + C86 100nF; EN2 (0V9) R35 10K, cap not fitted; EN3 (1V8) R34 100K + C87 100nF ("200K->100K" note). Delays: 1V8 10 ms, 3V3 20 ms.
- **EA3036C channels:** 220pF feed-forward caps, 40.2K/9.1K, 47K/100K, 200K/100K dividers (FB 0.6V), output caps 3V3 4.7uF x2, 0V9 10uF x2, 1V8 10uF + 4.7uF.
- **DDR divider** 127K/100K = 1.36V; EN pull-up R327 100K to 5V.
- **Filtered supplies:** ferrites (BLM15PD121SN1, 120R@100MHz) on OSC/PLL/OTP/ETH 1V8, ETH 3V3, CODEC 1V8; 1R on USB and MIPI 1V8; AVDD18_DDR 1uF + 100nF; CODEC 10uF + 100nF.
- **R313 0R** on CODEC_AVSS ("Place close to pin 37"), **R311 240R 1%** DRAM_ZQ, **R312 6.04K 1%** ETH_EXTR.
- **RTC supply:** D301 RB521S-30, R310 100R, C308 1uF; crystal and load caps fitted on Core1106, DNP here.
- **R328 0R** VDD_0V9 to VDD_ARM (Core1106 R10).
- **Decoupling banks:** VDD_ARM, VCC_DDR as Core1106.

## Differences and how each was closed

1. **DDR buck is a TLV62569 (Core1106: MP1605GTF-Z); C332 6.8pF is not in Core1106. CLOSED.** TLV62569 datasheet lists "C3, optional, 6.8 pF if it is needed" as a feed-forward cap that improves loop bandwidth / transient response (load step 0.8 A to 2 A tested with C3 = 6.8 pF). Source: TI `tlv62569.pdf`.
2. **Inductors are 1uH 4020 FHD4020S-1R0MT (Core1106: 1.5uH 2520). CLOSED for current, residual for ripple.** Distributor listings give Isat 11 A, Irms 5.8-6.7 A, DCR 23 mOhm: ample margin over the 1.6 A peak Luckfox annotates on 0V9. These are distributor figures (LCSC's datasheet link returns HTML), not the manufacturer PDF. Ripple is higher than with 1.5uH; the "1.0-2.2 uH allowed" claim for EA3036C comes from the generator notes and the EA3036C datasheet was not re-read.
3. **SPI NAND R329/R330 10K pull-ups on /WP (IO2) and /HOLD (IO3). CLOSED.** Winbond W25N01GV datasheet section 4.4: /HOLD (IO3) must be driven high by the host or have an external pull-up so it does not float; /WP and /HOLD are only functional in standard/dual SPI. Core1106 has eMMC, not SPI NAND, so these are not Core1106 circuits. In the Pico Pro Max schematic the flash IO2/IO3 pins are on FSPI_D2/D3; its series resistor on FSPI_CLK supports R306.
4. **MASKROM_JP301 (DNP, FSPI_CLK to GND). CLOSED.** Not in Core1106 or Pro Max schematics, which use a RECOVERY key on SARADC_IN0 (our PROG_SW302). Shorting the SPI NAND CLK pin to GND makes the boot ROM see no storage and enter MaskROM; documented on the Luckfox forum and the Calculinux "Erasing SPI NAND" guide as a last-resort recovery. Risk: may stress the flash if left shorted during power-up.
5. **VDD_0V9 bank has 8 caps (2x10uF, 2x1uF, 4x100nF); Core1106 has 7 (2x10uF, 2x1uF, 3x100nF). CLOSED.** One extra 100nF, harmless; keep.

## Provenance notes

- NAND flash, bridge/Ethernet and USB circuits are v2-specific; Core1106 is the reference for the SoC power, clocks, analog supplies, strap and decoupling circuits.
- Sources: Core1106.pdf and Luckfox-Pico-Pro-Max.pdf (LuckfoxTECH/Luckfox-Pico-docs), TI tlv62569.pdf, Winbond W25N01GV datasheet, Luckfox forum t=2018 and t=975, Calculinux NAND recovery guide.
