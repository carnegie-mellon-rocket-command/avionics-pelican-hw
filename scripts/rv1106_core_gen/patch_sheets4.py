exec(open("patch_sheets.py").read().split("# ====================== USB sheet")[0])
def del_block(t, kind, startswith, contains):
    for a, b in split_top(t):
        s = t[a:b]
        if s.startswith(startswith) and contains in s:
            return t[:a].rstrip("\t ") + t[b:].lstrip("\n") if False else t[:a] + t[b:]
    raise KeyError(startswith)
# ====================== Mic: AC-couple MIC0_N to mic ground (pseudo-differential)
t = load("microphone_pelican.kicad_sch")
ns["PATH"] = "/03ccc822-2fac-4029-af97-539e9460fe35/4aa55629-72f0-42cd-91f0-be24c8a25a9f"
t = del_wire(t, (83.82, 77.47), (124.46, 77.47))
t = del_block(t, "label", '(label "MIC0_N"', "(at 124.46 77.47")
ITEMS.clear(); REFC.update({"C": 502})
t = ensure_libsym(t, PROJ_LIBID["C1u"])
inst(PROJ_LIBID["C1u"], "C503", "1uF", 104.14, 77.47, 0, fp="C_GRM155R61A105KE15D:C_GRM155R61A105KE15D", ref_pos=(104.14, 72.39), val_pos=(104.14, 82.55), just_ref="left", just_val="left",
     extra=[("LCSC Part #", "C52923"), ("MPN", "CL05A105KA5NQNC"), ("Description", "AC-couples MIC0N to the mic ground so the codec VCM bias is not shorted (pseudo-differential mic)")])
wire((83.82, 77.47), (104.14, 77.47)); wire((111.76, 77.47), (124.46, 77.47))
ITEMS.append(f'(label "MIC0_N" (at 93.98 77.47 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{U()}"))')
t = append_items(t, ITEMS); open(SCH + "microphone_pelican.kicad_sch", "w").write(t); print("mic ok")

# ====================== Power: charger input limit -> USB500 (EN2=0, EN1=1) by hardware strap
t = load("power_pelican.kicad_sch")
ns["PATH"] = "/03ccc822-2fac-4029-af97-539e9460fe35/" + re.search(r'path "/03ccc822-2fac-4029-af97-539e9460fe35/([^"]+)"', t).group(1)
# R215's rail symbol #PWR0229: VCC_3V3 (power:VIN) -> GND (power:GND)
i = t.index('(property "Reference" "#PWR0229"'); j = t.rfind("(symbol\n", 0, i)
blk_end = split_top(t[j - 1:])[0][1] + j - 1 if False else None
k = t.index('(lib_id "power:VIN")', j); assert k - j < 60
t = t[:k] + '(lib_id "power:GND")' + t[k + len('(lib_id "power:VIN")'):]
t = set_power_value(t, "#PWR0229", "GND")
t = del_wire(t, (287.02, 111.76), (287.02, 119.38))
ITEMS.clear(); REFC.update({"PWR": 1100})
wire((287.02, 111.76), (284.48, 111.76))
ref = nref("PWR")
GEO["power:VIN"] = {1: [("1", 0, 0, 90)]}
inst("power:VIN", ref, "VCC_3V3", 284.48, 111.76, 0, hide_ref=True, val_pos=(284.48, 108.2), ref_pos=(284.48, 111.76), pins=["1"])
t = append_items(t, ITEMS); open(SCH + "power_pelican.kicad_sch", "w").write(t); print("power ok")
