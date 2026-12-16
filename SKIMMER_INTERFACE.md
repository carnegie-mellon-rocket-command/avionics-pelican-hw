> 2026-12-14 resume: current status and corrected USB-current/PHY caveats are in [PROGRESS_v2.md](PROGRESS_v2.md). Historical findings below do not establish tapeout readiness.

# Pelican–Skimmer interface development handoff

Status: design in progress. This file tracks the actual Pelican v2 schematic and must be updated when the bridge, USB descriptors, power behavior, or framing changes. Unverified items are explicitly marked.

## Agreed architecture

- Pelican retains its existing external USB-C port for charging, footage access, and recovery/flashing.
- The tall Ethernet jack is being replaced by an Ethernet-to-USB controller and a separate right-angle USB-C receptacle.
- The new link is independent of the RV1106 USB controller. Pelican uses its built-in Ethernet MAC/PHY toward the new bridge.
- Skimmer contains an Artix-7 XC7A100T and USB IP, with **no CPU or soft CPU**.
- Pelican's bridge is a USB **device**. Skimmer must implement a USB **host**, including a High-Speed PHY/interface and host-controller IP. USB device-only IP is insufficient.
- The input reaches Skimmer as USB transactions carrying Ethernet frames. It does not directly connect to an RMII Ethernet MAC.

## Required CPU-free Skimmer functions

1. Supply and protect USB VBUS; provide the correct Type-C host/source CC termination and attach behavior.
2. Reset the USB device, negotiate High Speed, enumerate descriptors, assign an address, and select a configuration.
3. Perform bridge-specific initialization and PHY/link configuration using USB control transfers.
4. Schedule Ethernet transmit/receive USB bulk endpoints; handle NAK, STALL, retry, disconnect, reset, and recovery.
5. Parse receive framing, lengths, status/error flags, packet boundaries, padding, and any aggregation. Discard complete invalid packets without losing framing.
6. Form transmit framing for outbound Ethernet control/data frames. ARP and any application responses require a transmit path even when video flows predominantly into Skimmer.
7. Extract the chosen IP/UDP/video payload and feed the per-Pelican FIFO, with clock-domain crossing, whole-packet drop behavior, and diagnostic counters.

Enumeration and bridge control may be hardwired RTL state machines for one fixed supported bridge. The selected USB IP must expose the required control and bulk transfer functions without requiring CPU firmware. Treat this as an IP-selection requirement, not an assumed feature.

## Performance and integration

The published Skimmer targets are 20Mb/s sustained and 40Mb/s peak aggregate across two Pelicans. Use USB 2.0 High Speed; do not budget these targets around 12Mb/s Full Speed. Validate effective bulk throughput and worst-case service gaps with both inputs active. Preserve the published buffering and whole-packet drop counters.

## Selected bridge (Pelican v2 schematic, 2026-12-14)

- Part: **Microchip LAN9500A-ABZJ** (USB 2.0 High-Speed device to 10/100 Ethernet MAC+PHY, 56-QFN), datasheet DS00001875D. Pelican's RV1106 internal 10/100 PHY is wired back-to-back to the LAN9500A internal PHY through one HX1188NL 1:1 magnetics module (hard-wired crossover; LAN9500A Auto-MDIX disabled by strap). The Ethernet link inside Pelican is therefore a real 100BASE-TX link that must auto-negotiate to **100 Mb/s full duplex**; Pelican software sees a normal `eth0`.
- Skimmer-facing connector: right-angle USB-C receptacle on Pelican (USB 2.0 data only; VBUS is sensed on VBUS_DET, **never used as Pelican power**). Pelican presents **Rd (5.1k) on CC1 and CC2** as a sink/UFP, so Skimmer must be the Type-C source (Rp on CC, 5 V on VBUS) and must tolerate Pelican not drawing power from VBUS. Pelican is **self-powered** (PWR_SEL strap = 1), no EEPROM fitted.
- Default USB identity without EEPROM (datasheet sec. 5.3): VID **0x0424**, PID **0x9E00**, device class 0xFF (vendor-specific), one configuration, one interface, **four endpoints: EP0 control, EP1 bulk-IN (0x81), EP2 bulk-OUT (0x02), EP3 interrupt-IN (0x83)**, bmAttributes default depends on the PWR_SEL / RMT_WKP straps (datasheet shows 0xA0 for bus-powered + remote wakeup; value for our self-powered strap is not verified). These are *vendor-specific* (not CDC-ECM/NCM), so Skimmer needs an LAN95xx-aware bulk framing engine, not a generic class driver. Treat PID/strings as unverified until read from a real unit.
- Bulk-IN (Ethernet to Skimmer): each Ethernet frame is prefixed by a 32-bit **RX status word** (frame length, error/filter flags; datasheet sec. 5.4.1, Table 5-40), optionally preceded by 0-3 padding bytes selected by HW_CFG.RXDOFF. Frames are packed back-to-back across USB packets; frame boundaries come only from the length field. Frames with FCS/length errors may still be delivered with error flags set and must be discarded by the RTL without losing framing.
- Bulk-OUT (Skimmer to Pelican): each Ethernet frame is prefixed by two 32-bit **TX command words (A and B)** carrying buffer size, first/last segment flags, and frame length (sec. 5.4.2). Skimmer needs a transmit path for ARP/ICMP/UDP control even if video flows mostly Pelican to Skimmer.
- Initialization over EP0 control transfers (LAN95xx register read/write vendor requests): reset, configure HW_CFG (RXDOFF, burst-cap), BULK_IN_DLY, MAC address, MAC_CR, PHY (MII over MDIO registers) auto-negotiation, then enable TX/RX. A hardwired RTL sequence can do this for one fixed part, but the exact register sequence must be taken from the datasheet's register chapter and validated on hardware; do not assume Linux `smsc95xx` behaviour is complete in RTL.
- Throughput: 100 Mb/s Ethernet behind USB 2.0 HS (480 Mb/s) leaves ample headroom for the published 20/40 Mb/s Skimmer targets. Latency/buffering is governed by LAN9500A's 20 KB RX FIFO and BULK_IN_DLY; Skimmer must poll bulk-IN often enough that two Pelicans never overflow that FIFO.

## Pelican-side interface summary for Skimmer RTL

| Item | Value (from v2 schematic) |
|------|---------------------------|
| Connector | USB-C receptacle USB801 (right angle), data D+/D- via ESD (USBLC6-2SC6) |
| Speed | USB 2.0 High-Speed device (falls back to FS) |
| CC | 5.1 kΩ to GND on CC1 and CC2 (UFP) |
| VBUS | sensed only (10 kΩ series / 100 kΩ pulldown into VBUS_DET) |
| Bridge | LAN9500A, internal PHY, no EEPROM, self-powered |
| Link inside Pelican | RV1106 MAC/PHY <-> 1:1 magnetics <-> LAN9500A PHY, 100 Mb/s |
| Pelican payload | video stream UDP/RTP-style Ethernet frames from the RV1106 (protocol/ports TBD) |

## Still to specify and verify

- Exact LAN95xx register initialization sequence, USB descriptor values read from real hardware, and TX/RX framing bit fields (copy from datasheet Tables 5-40..5-44 and the register chapter when writing RTL).
- Whether the RV1106 FEPHY + LAN9500A PHY pair auto-negotiates reliably through one transformer (hard-wired crossover): bench-verify link-up, packet error rate and EMC before committing Skimmer RTL.
- MAC/IP addressing, payload protocol/ports, maximum packet size, flow control, startup timing.
- Final VBUS contract (Skimmer-supplied, Pelican self-powered), hot-plug behaviour, and what Pelican does when VBUS disappears mid-recording.
- Skimmer-side: USB-C host/source CC circuit, VBUS switch/protection, High-Speed ULPI/UTMI+ PHY choice and host-controller IP supporting control, bulk and interrupt transfers without a CPU.

## Sources and change log

- Published Skimmer specification: <https://avionics.rocketcommand.org/projects/skimmer> (currently describes Ethernet ingest; USB is the user-authorized development revision).
- Published Pelican specification: <https://avionics.rocketcommand.org/projects/pelican>.
- 2026-12-14: recorded independent USB-link architecture and CPU-free Skimmer constraint.
- 2026-12-14: bridge selected and drawn (LAN9500A + HX1188NL magnetics + RA USB-C); framing/endpoint facts above are from datasheet DS00001875D; register-level details and hardware bring-up still unverified.

Pelican-side software and power signals: [PELICAN_SW_INTERFACE.md](PELICAN_SW_INTERFACE.md).
