exec(open("patch_sheets.py").read().split("# ====================== USB sheet")[0])
t = load("usb_pelican.kicad_sch")
ns["PATH"] = "/03ccc822-2fac-4029-af97-539e9460fe35/676f47cc-81fa-4570-932f-1e8291c2a37f"
ITEMS.clear(); REFC.update({"PWR": 720})
GEO["power:GND"] = {1: [("1", 0, 0, 270)]}
wire((111.76, 87.63), (111.76, 82.55))
ITEMS.append(f'(junction (at 111.76 82.55) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
ref = nref("PWR")
inst("power:GND", ref, "GND", 111.76, 100.33, 0, hide_ref=True, val_pos=(111.76, 104.14), ref_pos=(111.76, 100.33), pins=["1"])
t = append_items(t, ITEMS); open(SCH + "usb_pelican.kicad_sch", "w").write(t); print("ok")

# ====================== storage: 22R series on SDMMC_CLK (card side net SDMMC_CLK_CARD)
t = load("storage_pelican.kicad_sch")
ns["PATH"] = "/03ccc822-2fac-4029-af97-539e9460fe35/a85a53bb-5b50-475b-995a-b454556c96ce"
t = del_wire(t, (73.66, 41.91), (113.03, 41.91))
# rename the label at the connector end
m = re.search(r'\(label "SDMMC_CLK"\n\t\t\(at 113\.03 41\.91 \d+\)', t); assert m
t = t.replace(m.group(0), m.group(0).replace('"SDMMC_CLK"', '"SDMMC_CLK_CARD"'))
ITEMS.clear(); REFC.update({"R": 603})
t = ensure_libsym(t, PROJ_LIBID["R"])
inst(PROJ_LIBID["R"], "R604", "22R", 88.9, 41.91, 0, fp="R_RC0402FR:R_RC0402FR", ref_pos=(88.9, 38.1), val_pos=(88.9, 45.72), just_ref="left", just_val="left",
     extra=[("LCSC Part #", "C25092"), ("MPN", "0402WGF220JTCE"), ("Description", "SD clock series damping (Luckfox Core1106 R29 equivalent)")])
wire((73.66, 41.91), (88.9, 41.91)); wire((101.6, 41.91), (113.03, 41.91))
ITEMS.append(f'(label "SDMMC_CLK" (at 80.0 41.91 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{U()}"))')
t = append_items(t, ITEMS); open(SCH + "storage_pelican.kicad_sch", "w").write(t); print("storage ok")
