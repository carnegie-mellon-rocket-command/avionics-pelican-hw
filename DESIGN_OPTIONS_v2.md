# Pelican v2 unresolved design options

These are tradeoffs for review, not verified circuit changes. Electrical ratings, source contracts, timing, layout and hardware behavior still need design verification.

## 1. USB input current and power path

Present topology splits VUSB between BQ24074 IN and TPS2116 VIN1. BQ24074 USB500 limits only the charger branch, not mux/boost load. Rd-only attachment does not authorize a fixed 2A load or establish the available USB current.

- **Use BQ24074 power-path OUT for shared input budget.** Route system supply via managed OUT and set input limit; load gets priority and charger reduces current. Depending on load and input conditions, battery can supplement. Tradeoffs: needs switch/soft-off redesign because BQ24074 OUT is battery-backed; fixed USB500 is inappropriate before USB configuration or where a lower limit applies, and may not run the board indefinitely if load exceeds the contract. Validate OUT voltage, efficiency, battery current, thermal behavior and startup.
- **Use a power-path charger / input manager with Type-C current detection and explicit system-off control.** One coordinated component manages input budget, charging and battery supplementation. Tradeoffs: more complex part selection, board and firmware changes; validate source limits, power dissipation, battery charging safety and switch timing. Distinguish Type-C current advertisement from USB Power Delivery; do not claim PD without an actual PD controller.
- **Keep the current architecture but add shared input-current measurement and coordinated limiting upstream.** Control both charging and system consumption or throttle/shut down system before the budget is exceeded. Tradeoffs: more control logic, transients and firmware failure cases; an upstream current limiter alone causes load sag if the system requires more current and does not automatically provide battery supplementation.

Recommendation: evaluate an integrated power-path solution with proper source-current detection and hardware-enforced limits, including a genuinely off state. First obtain worst-case power/load budget and define what happens when USB is attached, detached, or too weak.

## 2. RV1106–Skimmer data interface

- **Keep LAN9500A bridge and single transformer.** Preserves Pelican's independent programming USB and provides USB device interface to Skimmer. Tradeoffs: additional BOM/power/space; Skimmer needs USB host controller and PHY, and LAN9500A USB protocol support. Single-transformer RV1106/bridge PHY coupling still needs authoritative component-level bias, termination, polarity, transformer and interoperability evidence. Auto-MDIX does not prove analog compatibility.
- **Route RV1106 Ethernet PHY to Skimmer Ethernet PHY.** Removes bridge and back-to-back PHY link from Pelican; Skimmer uses Ethernet MAC/PHY. Tradeoffs: both sides need compatible magnetics/bias and connector/pinout; cable/EMI/isolation must be designed. USB-C connector alone does not convert Ethernet to USB. Sending Ethernet over a dedicated Type-C-style cable/pinout would be a custom interface, not standard USB; prevent misconnection and verify orientation, CC and cable characteristics.
- **Use RV1106's native USB 2.0 controller directly to Skimmer.** RV1106 has one USB 2.0 host/device controller. Skimmer can host a USB gadget implemented on Pelican, eliminating the Ethernet/USB bridge and transformer. Tradeoffs: programming/recovery currently uses the same controller: use a shared connector, mux/switch, or change service workflow. Pelican gadget protocol/driver and CPU-free Skimmer USB host/PHY and transfer handling remain to be designed. Ethernet frames over USB (e.g. a Linux USB gadget) still require suitable Skimmer host/protocol support; a simpler custom bulk stream is another option.

Recommendation: first decide if Skimmer genuinely needs standards-compatible USB. If not, evaluate Ethernet to Skimmer using an appropriate connector. If yes, assess a shared native RV1106 USB interface against service/programming and FPGA USB-host complexity before committing to the bridge.

## 3. BQ24074 safety timers

- **Leave TMR floating:** selects internal default precharge/fast-charge timers. Datasheet typical values 30 minutes and 5 hours; actual min/max differ. During fast charge, TI states the timer slows proportionally under DPPM, input voltage limiting, or thermal regulation. LOW charge current alone should not be assumed to defeat that mechanism; check the exact operating condition and full battery charging profile. Failure asserts a flashing CHG indication.
- **Use 18kΩ–72kΩ from TMR to ground:** choose a longer or shorter timer per datasheet (`tPRECHG = K_TMR × R_TMR`, `tMAXCHG = 10 × K_TMR × R_TMR`; factor has tolerance). Tradeoffs: one part and design effort; longer timeout allows longer fault exposure. Choose based on battery capacity, allowable charge current, cell protection and fault behavior.
- **Keep timers disabled:** no timer faults during long charging, but removes this independent timeout protection. Do not choose this solely for convenience; battery protection and temperature monitoring are separate functions and do not automatically replace a charging timer.

Recommendation: enable the default timer or a calculated resistor-based value after selecting input-current and battery parameters. Define CHG fault reporting and service recovery.
