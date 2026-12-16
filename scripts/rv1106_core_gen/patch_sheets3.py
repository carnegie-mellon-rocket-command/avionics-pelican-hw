exec(open("patch_sheets.py").read().split("# ====================== USB sheet")[0])
t = load("usb_pelican.kicad_sch")
ns["PATH"] = "/03ccc822-2fac-4029-af97-539e9460fe35/676f47cc-81fa-4570-932f-1e8291c2a37f"
t = del_wire(t, (109.22, 82.55), (128.27, 82.55))
ITEMS.clear()
for a, b in (((109.22, 82.55), (111.76, 82.55)), ((111.76, 82.55), (118.11, 82.55)), ((118.11, 82.55), (128.27, 82.55))): wire(a, b)
t = append_items(t, ITEMS); open(SCH + "usb_pelican.kicad_sch", "w").write(t); print("ok")
