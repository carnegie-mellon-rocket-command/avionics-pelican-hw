# Pelican v2 software interface

This describes intended behavior and the current v2 schematic, not verified firmware behavior. The software implementation, bootloader/device tree and startup pin states need independent review against the actual board.

## Power and status signals

| Signal | RV1106 pin | Direction | Intended meaning |
|---|---|---|---|
| `SW_STAT_N` | 113, GPIO2_A4 | input | LOW when panel switch opens; HIGH when closed and 3.3V is present. Active low means LOW requests shutdown. |
| `PWR_HOLD` | 114, GPIO2_A5 | output | HIGH turns Q201 on to hold battery-path Q203 on. LOW releases the battery hold. |
| `BRIDGE_RST` | 86, GPIO1_D2 | output | HIGH turns Q801 on and pulls LAN9500A reset low. LOW releases reset. |
| `CHG_STAT_N` | 110, GPIO2_A1 | input | BQ24074 open-drain charge status: LOW while charging; it can flash on a timer fault. Verify exact modes in the charger datasheet. |
| `CHG_IN_VLD_N` | 111, GPIO2_A2 | input | BQ24074 open-drain input status: LOW when input is valid under the charger's conditions. |
| `PWR_SRC_STAT` | 112, GPIO2_A3 | input | TPS2116 source status. Confirm polarity and source-switch interpretation from datasheet and device tree. |
| `USB_DET` | 25, USB_VBUSDET | input | Detects USB VBUS through the schematic divider; confirm controller integration. |
| `VBAT_SNS` | 22, SARADC_IN1 | analog input | Battery through 200k/100k divider. Convert using calibrated ADC reference and divider tolerance; no load compensation established. |

## Intended shutdown sequence

1. When booting from battery with the panel switch closed, assert `PWR_HOLD` promptly and keep it HIGH while the system runs. Verify boot pin defaults and worst-case timing. No boot-latch timing guarantee has been established.
2. Debounce `SW_STAT_N`. Once LOW is stable, stop recording, flush and close files, sync storage, and shut down cleanly.
3. Release `PWR_HOLD` LOW after shutdown is safe. With USB absent and the switch still open, the battery path should turn off. If USB remains present, the existing mux may keep the board powered; wake/restart behavior must be designed with the unresolved USB power-path change.
4. If the switch closes again during shutdown, firmware policy must be defined. Avoid releasing the hold before data is safe. A closed switch can keep the battery path enabled regardless of `PWR_HOLD`.

`SW_STAT_N` was previously named `SW_STAT`; update firmware, device tree, board overlays, tests, pin maps and documentation when those exist. GPIO numbers above are SoC pin names, not Linux GPIO line numbers. Define bridge reset timing and verify startup pulls with the RV1106 and LAN9500A specifications. The current hardware does not prove the GPIO pin defaults or that a reset pulse recovers every bridge fault.

## Data and boot interfaces

- Camera: MIPI CSI-2 plus camera I²C, clock and reset. Sensor identity, lane order, clock and driver/device-tree configuration need confirmation.
- Storage: microSD over SDMMC. Boot uses W25N01GV SPI NAND; firmware/bootloader support for the exact NAND is not yet validated. A DNP MaskROM jumper is present for recovery, subject to access and procedure verification.
- Microphone: AC-coupled `MIC0_P` and `MIC0_N`; codec gain, routing and bias settings need verification against the microphone and codec.
- Bridge: RV1106 Ethernet PHY connects through magnetics to LAN9500A; LAN9500A appears to Skimmer as a USB device. Ethernet PHY interoperability, bridge enumeration, driver support, MAC provisioning and packet transport are unverified. See [SKIMMER_INTERFACE.md](SKIMMER_INTERFACE.md).
- RTC has no backup source; user does not plan to rely on it. Define the source of recording timestamps separately.

No software or device-tree files were changed in this hardware task. No firmware, electrical startup, recording, bridge or shutdown behavior was bench-tested.
