import sys, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ns = {"__file__": os.path.join(HERE, "build_head.py"), "__name__": "bh"}
exec(compile(open(os.path.join(HERE, "build_head.py")).read(), "build_head.py", "exec"), ns)
globals().update({k: v for k, v in ns.items() if not k.startswith("__")})
G = 2.54
SCH = HW2 + "/schematics/"

def load(name): return open(SCH + name).read()
def ensure_libsym(t, lib_id):
    if f'(symbol "{lib_id}"' in t[:t.index("(wire")]: return t
    i = t.index("(lib_symbols") ; j = t.index("\n\t)\n", i)   # end of lib_symbols block
    return t[:j] + "\n" + LIBS[lib_id] + t[j:]
def del_wire(t, a, b):
    pat = re.compile(r'\n\t\(wire\n\t\t\(pts\n\t\t\t\(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)\n\t\t\)\n(?:\t\t[^\n]*\n)*?\t\)')
    n = 0
    def f(m):
        nonlocal n
        c = [float(x) for x in m.groups()]
        if ({(c[0], c[1]), (c[2], c[3])} == {a, b}): n += 1; return ""
        return m.group(0)
    t2 = pat.sub(f, t); assert n == 1, (a, b, n); return t2
def set_power_value(t, ref, val):
    i = t.index(f'(property "Reference" "{ref}"'); j = t.index('(property "Value" "', i)
    k = t.index('"', j + 19)
    return t[:j + 19] + val + t[k:]
def append_items(t, items): i = t.rfind("\n)"); return t[:i + 1] + "\n".join(items) + "\n" + t[i + 1:]

# ====================== USB sheet: tie connector GND pins to GND, keep shield on GNDUSB with C701 + 1M bleed
t = load("usb_pelican.kicad_sch")
ns["PATH"] = "/03ccc822-2fac-4029-af97-539e9460fe35/676f47cc-81fa-4570-932f-1e8291c2a37f"
t = set_power_value(t, "#PWR0703", "GND")                      # A1/B1 -> GND
t = set_power_value(t, "#PWR0704", "GND")                      # R701/R702 bottoms -> GND
t = del_wire(t, (105.41, 82.55), (109.22, 82.55))               # split CC pulldowns from C701/shield
t = del_wire(t, (128.27, 80.01), (128.27, 82.55))               # split A12/B12 from shield
ITEMS.clear()
REFC.update({"PWR": 710, "R": 704, "C": 700})
def gnd_sym(net, x, y):
    ref = nref("PWR")
    inst("power:GND", ref, net, x, y, 0, hide_ref=True, val_pos=(x, y + 3.81), ref_pos=(x, y), pins=["1"], extra=[("Description", f'Power symbol creates a global label with name "{net}"')])
GEO["power:GND"] = {1: [("1", 0, 0, 270)]}
wire((128.27, 80.01), (124.46, 80.01)); gnd_sym("GND", 124.46, 80.01)       # A12/B12 -> GND
gnd_sym("GNDUSB", 118.11, 82.55)                                             # right piece: C701 top + shield = GNDUSB
# 1M bleed from GNDUSB to GND (new part)
t = ensure_libsym(t, PROJ_LIBID["R"])
ref = "R705"
inst(PROJ_LIBID["R"], ref, "1M", 112.0, 88.0, 270, fp="R_RC0402FR:R_RC0402FR", extra=[("LCSC Part #", "C26083"), ("MPN", "0402WGF1004TCE"), ("Description", "Bleed: shield net GNDUSB to GND")])
for p_, net in (("1", None), ("2", None)): pass
t = append_items(t, ITEMS)
open(SCH + "usb_pelican.kicad_sch", "w").write(t)
print("usb sheet patched; R705 pins:", [pin_end(PROJ_LIBID["R"], 1, n_, 112.0, 88.0, 270)[0] for n_ in ("1", "2")])
