# Pelican v2 PCB queue

Current status and remaining design decisions: [PROGRESS_v2.md](PROGRESS_v2.md).

## Done this resume

- [x] SW_STAT_N diode and battery/GPIO isolation; LOW indicates open switch. See PELICAN_SW_INTERFACE.md.
- [x] Schematic/PCB sync, right-angle USB801, R604/R705/C503/Q801/C820.
- [x] MCU/support lower by 4mm; board outline/mechanical interfaces preserved.
- [x] Buck/charger/decoupler placement rework; native placement DRC and parity pass.
- [x] Bridge differential-pair naming, netclasses, per-pair skew rules.
- [x] Silkscreen layers hidden for now.

## Next

- [ ] Resolve whole-board USB current/power-path and charger timer policy.
- [ ] Close single-transformer PHY/reference and land-pattern signoff.
- [ ] Establish stackup and impedance geometry; trial-route CSI, Ethernet and both USB paths.
- [ ] Refine 0.9V buck loop, VIN7 capacitor access and feedback routing with actual copper.
- [ ] Preserve quiet mic path; route remaining SD/GPIO/debug/power nets.
- [ ] Thermal/GND vias, planes and return paths, full DRC/DFM, firmware polarity/reset integration.
- [ ] Review supplier model alignment and enclosure; final silkscreen, BOM/CPL/Gerbers/panelization and final STEP export.

499 unconnected items remain. All 49 PCB warnings are deferred silkscreen issues. Older qa renders and pelican.step are stale.
