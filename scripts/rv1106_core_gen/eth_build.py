#!/usr/bin/env python3
"""Generate the Ethernet-to-USB bridge sheet (replaces the RJ45 sheet) for avionics-pelican-hw-2."""
import sys, os, re, math, sqlite3
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_head.py")).read()
ns = {"__file__": os.path.join(HERE, "build_head.py"), "__name__": "bh"}
exec(compile(src, "build_head.py", "exec"), ns)
g = ns
globals().update({k: v for k, v in ns.items() if not k.startswith("__")})

ETH_SHEET = "/Users/rahimmalik/Developer/CMRC/avionics-pelican-hw-2/schematics/ethernet_pelican.kicad_sch"
ETH_ORIG = "/Users/rahimmalik/Developer/CMRC/avionics-pelican-hw/schematics/ethernet_pelican.kicad_sch"
g["PATH"] = "/03ccc822-2fac-4029-af97-539e9460fe35/21ae68ba-843b-4af3-805b-206ec5f29f16"
REFC.update({"C": 800, "R": 802, "FB": 800, "D": 800, "L": 800, "PWR": 810})
DB = sqlite3.connect("/Users/rahimmalik/Library/Application Support/kicad-mcp/jlcpcb_parts.db")
def lcsc(mpn):
    r = DB.execute("select lcsc from components where mfr_part=? order by stock desc limit 1", (mpn,)).fetchone()
    assert r, mpn
    return r[0]

# ------------------------------------------------------------------ extra passive values
LCSC_R.update({"49.9": (lcsc("0402WGF499JTCE"), "0402WGF499JTCE"), "12K": ("C25752", "0402WGF1202TCE"),
               "5K1": ("C25905", "0402WGF5101TCE"), "1K": ("C11702", "0402WGF1001TCE")})
LCSC_C.update({"33pF": ("C100n", lcsc("0402CG330J500NT"), "0402CG330J500NT"), "1nF": ("C100n", "C53084479", "CC0603CG100V102JN"),
               "10nF": ("C100n", "C15195", "CL05B103KO5NNNC")})

# ------------------------------------------------------------------ new library symbols
# right-angle USB-C: stock HRO TYPE-C-31-M-12 footprint (LCSC C165948); symbol = project USB4120 pin layout with shield pad "SH"
_ra = proj_symbol("J_USB4120-03-C", "USB4120-03-C").replace('"J_USB4120-03-C:USB4120-03-C"', '"J_TYPEC31M12:USB_C_RA"').replace('(number "0"', '(number "SH"')
_ra = re.sub(r'"USB4120-03-C_(\d+)_(\d+)"', r'"USB_C_RA_\1_\2"', _ra)
_ra = re.sub(r'\(pin power_out line(\s*\(at [^)]*\)\s*\(length [\d.]+\)\s*\(name "VBUS)', r'(pin passive line\1', _ra)
_ra = _ra.replace('(property "Value" "USB4120-03-C"', '(property "Value" "TYPE-C-31-M-12"').replace("J_USB4120-03-C:J_USB4120-03-C_SMD", "J_TYPEC31M12:USB_C_Receptacle_HRO_TYPE-C-31-M-12")
LIBS["J_TYPEC31M12:USB_C_RA"] = _ra; PROJ_LIBID["USB_RA"] = "J_TYPEC31M12:USB_C_RA"; GEO["J_TYPEC31M12:USB_C_RA"] = parse_geo_text(_ra)
PROJ_PARTS["C1n"] = ("C_CC0603CG100V102JN", "CC0603CG100V102JN")
for _k in ("C1n",):
    _lib, _sym = PROJ_PARTS[_k]; PROJ_LIBID[_k] = f"{_lib}:{_sym}"; LIBS[PROJ_LIBID[_k]] = proj_symbol(_lib, _sym); GEO[PROJ_LIBID[_k]] = parse_geo_text(LIBS[PROJ_LIBID[_k]])
LCSC_C["1nF"] = ("C1n", "C53084479", "CC0603CG100V102JN")
for lib, sym in (("D_USBLC6-2SC6", "USBLC6-2SC6"), ("Q_NDS7002A", "NDS7002A")):
    lid = f"{lib}:{sym}"; PROJ_LIBID[sym] = lid; LIBS[lid] = proj_symbol(lib, sym); GEO[lid] = parse_geo_text(LIBS[lid])

LAN_LEFT = [("25", "VDD33IO", "power_in"), ("35", "VDD33IO", "power_in"), ("48", "VDD33IO", "power_in"), ("51", "VDD33IO", "power_in"), ("52", "VDD33IO", "power_in"),
            ("4", "VDD33A", "power_in"), ("9", "VDD33A", "power_in"), ("15", "VDD33A", "power_in"), ("21", "VDDCORE", "power_in"), ("50", "VDDCORE", "power_in"),
            ("10", "VDDPLL", "power_in"), ("17", "VDDUSBPLL", "power_in"), ("49", "TEST1", "passive"), ("13", "TEST2", "passive"), ("33", "TEST3", "passive"),
            ("29", "EECLK/PWR_SEL", "passive"), ("31", "EEDO/AUTOMDIX_EN", "passive"), ("34", "PHY_SEL", "passive"), ("24", "nRESET", "passive"),
            ("7", "NC", "passive"), ("14", "NC", "passive"), ("1", "nPHY_INT", "passive"), ("22", "MDC/GPIO2", "passive"), ("23", "MDIO/GPIO1", "passive"),
            ("26", "nFDX_LED/GPIO8", "passive"), ("27", "nLNKA_LED/GPIO9", "passive"), ("28", "nSPD_LED/GPIO10", "passive"), ("30", "EECS", "passive"), ("32", "EEDI", "passive"),
            ("36", "nTRST/RXD0", "passive"), ("37", "TDO/nPHY_RST", "passive"), ("38", "TCK/RXD1", "passive"), ("39", "TMS/RXD2", "passive"), ("40", "TDI/RXD3", "passive"),
            ("41", "RXCLK", "passive"), ("42", "RXDV", "passive"), ("43", "TXEN", "passive"), ("44", "RXER", "passive"), ("45", "CRS/GPIO3", "passive"), ("46", "COL/GPIO0", "passive"),
            ("47", "TXCLK", "passive"), ("53", "TXD3/GPIO7/EEP_SIZE", "passive"), ("54", "TXD2/GPIO6/PORT_SWAP", "passive"), ("55", "TXD1/GPIO5/RMT_WKP", "passive"),
            ("56", "TXD0/GPIO4/EEP_DISABLE", "passive"), ("57", "VSS (exposed pad)", "power_in")]
LAN_RIGHT = [("3", "TXP", "passive"), ("2", "TXN", "passive"), ("6", "RXP", "passive"), ("5", "RXN", "passive"), ("8", "EXRES", "passive"),
             ("12", "USBDP", "passive"), ("11", "USBDM", "passive"), ("16", "USBRBIAS", "passive"), ("18", "XI", "passive"), ("19", "XO", "passive"), ("20", "VBUS_DET", "passive")]
n = max(len(LAN_LEFT), len(LAN_RIGHT))
LAN_TXT, LAN_GEO = make_symbol("LAN9500A", "U", "LAN9500A-ABZJ", {1: dict(title="LAN9500A USB 2.0 to 10/100 Ethernet", w=50.8, h=(n + 2) * G, left=LAN_LEFT, right=LAN_RIGHT)},
    footprint="Package_DFN_QFN:QFN-56-1EP_8x8mm_P0.5mm_EP5.9x5.9mm", datasheet="https://ww1.microchip.com/downloads/en/DeviceDoc/00001875D.pdf",
    desc="")
LIBS["P_LAN9500A:LAN9500A"] = LAN_TXT.replace('(symbol "LAN9500A"', '(symbol "P_LAN9500A:LAN9500A"', 1); GEO["P_LAN9500A:LAN9500A"] = LAN_GEO

XF_LEFT = [("1", "TD+", "passive"), ("2", "TCT", "passive"), ("3", "TD-", "passive"), ("6", "RD+", "passive"), ("7", "RCT", "passive"), ("8", "RD-", "passive")]
XF_RIGHT = [("16", "TX+", "passive"), ("15", "CMT_TX", "passive"), ("14", "TX-", "passive"), ("11", "RX+", "passive"), ("10", "CMT_RX", "passive"), ("9", "RX-", "passive")]
XF_TXT, XF_GEO = make_symbol("HX1188NL", "T", "HX1188NLT", {1: dict(title="HX1188NL 10/100 1:1 magnetics", w=22.86, h=(len(XF_LEFT) + 2) * G, left=XF_LEFT, right=XF_RIGHT)},
    footprint="T_HX1188NLT:HX1188NL", datasheet="https://www.pulseelectronics.com/", desc="")
LIBS["T_HX1188NLT:HX1188NL"] = XF_TXT.replace('(symbol "HX1188NL"', '(symbol "T_HX1188NLT:HX1188NL"', 1); GEO["T_HX1188NLT:HX1188NL"] = XF_GEO

# ------------------------------------------------------------------ helpers
def box(x0, y0, x1, y1, title):
    ITEMS.append(f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0) (type default)) (fill (type none)) (uuid "{U()}"))')
    ITEMS.append(f'(text "{esc(title)}" (exclude_from_sim no) (at {round(x0 + 1.27, 2)} {round(y0 + 3.81, 2)} 0) (effects (font (size 2.54 2.54) (thickness 0.508) bold) (justify left)) (uuid "{U()}"))')
def bus_wire(a, b): ITEMS.append(f'(bus (pts (xy {round(a[0],4)} {round(a[1],4)}) (xy {round(b[0],4)} {round(b[1],4)})) (stroke (width 0) (type default)) (uuid "{U()}"))')
def bus_entry(x, y): ITEMS.append(f'(bus_entry (at {round(x,4)} {round(y,4)}) (size 2.54 2.54) (stroke (width 0) (type default)) (uuid "{U()}"))')
def bus_label(name, pt):
    ITEMS.append(f'(global_label "{{{name}}}" (shape bidirectional) (at {round(pt[0],4)} {round(pt[1],4)} 0) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify left)) (uuid "{U()}") '
                 f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {round(pt[0],4)} {round(pt[1],4)} 0) (hide yes) (show_name no) (do_not_autoplace no) (effects (font (size 1.27 1.27)) (justify left))))')
def ic_eth(lib, ref, value, x, y, netmap, fp="", extra=(), unit=1, rot=0, stub=2 * G, scope="L"):
    inst(lib, ref, value, x, y, rot, unit=unit, fp=fp, ref_pos=(x, y - 3.0), val_pos=(x, y - 1.2), just_ref="left", just_val="left", extra=extra, pins=[gg[0] for gg in GEO[lib][unit]])
    for num, net in netmap.items():
        pe, d = pin_end(lib, unit, num, x, y, rot)
        if net is None: noconnect(pe)
        else: attach(net, pe, d, stub=stub, scope=("G" if net in RAILS or net in ("GND", "BRIDGE_RST", "VBUS_DET_X") else "L"))
def res(val, x, y, top, bot, **kw): return part("R", val, x, y, top, bot, **kw)
def cap(val, x, y, top, bot, **kw): return part("C", val, x, y, top, bot, **kw)

# ------------------------------------------------------------------ sheet
def build():
    t = open(ETH_ORIG).read()
    top = split_top(t)
    lib_a = [a for a, b in top if t[a:a + 12] == "(lib_symbols"][0]
    header = t[:lib_a].replace('(paper "A5")', '(paper "A2")')

    # ===== USB-C device port
    box(15.24, 20.32, 150.0, 150.0, "USB Type-C device port (Pelican to Skimmer) - USB 2.0 data only")
    ic_eth(PROJ_LIBID["USB_RA"], "USB801", "TYPE-C-31-M-12", 62.0, 62.0,
           {"A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "A4": "VBUS_BR", "B4": "VBUS_BR", "A9": "VBUS_BR", "B9": "VBUS_BR",
            "A5": "CC1_BR", "B5": "CC2_BR", "A6": "USB_CONN_P", "B6": "USB_CONN_P", "A7": "USB_CONN_N", "B7": "USB_CONN_N", "A8": None, "B8": None, "SH": "GND"},
           fp="J_TYPEC31M12:USB_C_Receptacle_HRO_TYPE-C-31-M-12", extra=[("LCSC Part #", "C165948"), ("MPN", "TYPE-C-31-M-12")])
    bom("USB801", "TYPE-C-31-M-12", "C165948", "TYPE-C-31-M-12")
    res("5K1", 100.0, 44.0, "CC1_BR", "GND"); res("5K1", 112.0, 44.0, "CC2_BR", "GND")
    text("Rd: Pelican is a USB device (UFP)", 96.0, 36.0, 1.27)
    ic_eth(PROJ_LIBID["USBLC6-2SC6"], "ESD_D801", "USBLC6-2SC6", 112.0, 88.0,
           {"6": "USB_CONN_N", "4": "USB_CONN_P", "2": "GND", "5": "VBUS_BR", "1": "BR_USB_N", "3": "BR_USB_P"},
           fp="D_USBLC6-2SC6:D_USBLC6-2SC6", extra=[("LCSC Part #", "C7519"), ("MPN", "USBLC6-2SC6")])
    bom("ESD_D801", "USBLC6-2SC6", "C7519", "USBLC6-2SC6")
    text("VBUS is sensed only (VBUS_DET), never used as a supply", 84.0, 118.0, 1.27)
    res("10K", 96.0, 132.0, "VBUS_BR", "VBUS_DET"); res("100K", 110.0, 132.0, "VBUS_DET", "GND")

    # ===== bridge core
    box(155.0, 20.32, 305.0, 312.0, "Ethernet to USB bridge (LAN9500A, internal 10/100 PHY)")
    LAN = "P_LAN9500A:LAN9500A"
    ic_eth(LAN, "BRIDGE_U801", "LAN9500A-ABZJ", 180.0, 40.0,
           {"25": "VCC_3V3", "35": "VCC_3V3", "48": "VCC_3V3", "51": "VCC_3V3", "52": "VCC_3V3", "4": "LAN_AVDD33", "9": "LAN_AVDD33", "15": "LAN_AVDD33",
            "21": "LAN_VDDCORE", "50": "LAN_VDDCORE", "10": "LAN_VDDPLL", "17": "LAN_VDDUSBPLL", "49": "VCC_3V3", "13": "GND", "33": "GND",
            "29": "PWR_SEL", "31": "AUTOMDIX_EN", "34": None, "24": "LAN_RESET_N", "7": None, "14": None, "1": None, "22": None, "23": None, "26": None, "27": None, "28": None,
            "30": None, "32": None, "36": None, "37": None, "38": None, "39": None, "40": None, "41": None, "42": None, "43": None, "44": None, "45": None, "46": None, "47": None,
            "53": None, "54": None, "55": None, "56": None, "57": "GND",
            "3": "LAN_TX_P", "2": "LAN_TX_N", "6": "LAN_RX_P", "5": "LAN_RX_N", "8": "LAN_EXRES", "12": "BR_USB_P", "11": "BR_USB_N", "16": "LAN_USBRBIAS",
            "18": "LAN_XI", "19": "LAN_XO", "20": "VBUS_DET"},
           fp="Package_DFN_QFN:QFN-56-1EP_8x8mm_P0.5mm_EP5.9x5.9mm", extra=[("LCSC Part #", "C2651877"), ("MPN", "LAN9500A-ABZJ-TR")])
    bom("BRIDGE_U801", "LAN9500A-ABZJ", "C2651877", "LAN9500A-ABZJ-TR")
    box(165.0, 184.0, 300.0, 308.0, "")  # decoupling / config area outline (inner)
    text("Straps: self-powered (PWR_SEL=1), Auto-MDIX enabled (survives a wrong pair swap), internal PHY, no EEPROM", 167.0, 190.0, 1.27)
    res("10K", 175.0, 206.0, "VCC_3V3", "PWR_SEL"); res("10K", 189.0, 206.0, "VCC_3V3", "AUTOMDIX_EN"); res("10K", 203.0, 206.0, "VCC_3V3", "LAN_RESET_N")
    cap("100nF", 217.0, 206.0, "LAN_RESET_N", "GND")
    ic_eth(PROJ_LIBID["NDS7002A"], "Q801", "NDS7002A", 262.0, 196.0, {"D": "LAN_RESET_N", "G": "BRIDGE_RST", "S": "GND"},
           fp="Q_NDS7002A:Q_NDS7002A", extra=[("LCSC Part #", "C74715"), ("MPN", "NDS7002A"), ], stub=G)
    bom("Q801", "NDS7002A", "C74715", "NDS7002A")
    text("SoC resets the bridge: BRIDGE_RST high = reset", 252.0, 188.0, 1.27)
    res("12K", 233.0, 206.0, "LAN_EXRES", "GND"); res("12K", 247.0, 206.0, "LAN_USBRBIAS", "GND")
    text("25 MHz crystal", 167.0, 226.0, 1.27)
    ic_eth("Device:Crystal_GND24", "XTAL_Y801", "25MHz", 190.0, 240.0, {"1": "LAN_XI", "3": "LAN_XO", "2": "GND", "4": "GND"},
           fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", extra=[("LCSC Part #", "C2842189"), ("MPN", "XC32M4-25.000-F20NJDT")])
    bom("XTAL_Y801", "25MHz", "C2842189", "XC32M4-25.000-F20NJDT")
    cap("33pF", 222.0, 240.0, "LAN_XI", "GND"); cap("33pF", 236.0, 240.0, "LAN_XO", "GND")
    text("Supply decoupling (datasheet Fig. 4-1)", 167.0, 256.0, 1.27)
    bank(175.0, 276.0, "VCC_3V3", ["100nF"] * 5, title="VDD33IO x5 (pins 25,35,48,51,52)")
    part("FB", "BLM15PD121SN1", 175.0, 296.0, "VCC_3V3", "LAN_AVDD33")
    bank(195.0, 296.0, "LAN_AVDD33", ["100nF", "100nF", "100nF", "100nF", "10uF"], title="VDD33A x3 + analog node")
    bank(250.0, 276.0, "LAN_VDDCORE", ["1uF", "100nF"], title="VDDCORE (1uF low ESR)")
    part("FB", "BLM15PD121SN1", 252.0, 296.0, "LAN_VDDCORE", "LAN_VDDPLL"); cap("100nF", 266.0, 296.0, "LAN_VDDPLL", "GND")
    part("FB", "BLM15PD121SN1", 278.0, 296.0, "LAN_VDDCORE", "LAN_VDDUSBPLL"); cap("100nF", 292.0, 296.0, "LAN_VDDUSBPLL", "GND")
    flag("LAN_AVDD33", 166.0, 300.0); flag("LAN_VDDCORE", 244.0, 300.0); flag("LAN_VDDPLL", 272.0, 302.0); flag("LAN_VDDUSBPLL", 298.0, 302.0)

    # ===== magnetics + PHY coupling
    box(310.0, 20.32, 410.0, 150.0, "Back-to-back 10/100 magnetics: RV1106 PHY to LAN9500A PHY")
    TX = "T_HX1188NLT:HX1188NL"
    ic_eth(TX, "XFMR_T801", "HX1188NLT", 335.0, 45.0,
           {"1": "LAN_TX_P", "2": "LAN_AVDD33", "3": "LAN_TX_N", "6": "LAN_RX_P", "7": "LAN_AVDD33", "8": "LAN_RX_N",
            "10": "CT_TX", "15": "CT_RX"}, fp="T_HX1188NLT:HX1188NL", extra=[("LCSC Part #", "C9363"), ("MPN", "HX1188NLT")])
    bom("XFMR_T801", "HX1188NLT", "C9363", "HX1188NLT")
    # media side with ETH bus (RV1106 TX/RX are crossed onto the transformer: LAN TX -> RV1106 RX)
    lib = TX; x, y = 335.0, 45.0
    for pin, net in (("16", "ETH_RX_P"), ("14", "ETH_RX_N"), ("11", "ETH_TX_P"), ("9", "ETH_TX_N")):
        pe, d = pin_end(lib, 1, pin, x, y, 0)
        xb = round(pe[0] + 27.94, 4)
        wire(pe, (xb - G, pe[1])); label(net, (round(pe[0] + G, 4), pe[1]), (1, 0), "L"); bus_entry(xb - G, pe[1])
    ys = []
    for pin in ("16", "14", "11", "9"): ys.append(pin_end(lib, 1, pin, x, y, 0)[0][1])
    bus_wire((round(pin_end(lib, 1, "16", x, y, 0)[0][0] + 27.94, 4), min(ys) + G), (round(pin_end(lib, 1, "16", x, y, 0)[0][0] + 27.94, 4), max(ys) + G))
    bus_label("ETH", (round(pin_end(lib, 1, "16", x, y, 0)[0][0] + 27.94, 4), max(ys) + G))
    # PHY-side terminations (49.9R to analog 3.3V)
    for k, net in enumerate(("LAN_TX_P", "LAN_TX_N", "LAN_RX_P", "LAN_RX_N")):
        res("49.9", 322.0 + 12 * k, 100.0, "LAN_AVDD33", net)
    text("4x 49.9R to the analog 3.3V node as in the LAN950x reference", 312.0, 86.0, 1.27)
    # RV1106 side centre-tap bias (as v1 CT_TX/CT_RX)
    text("RV1106 side centre taps (v1 scheme)", 312.0, 118.0, 1.27)
    cap("10nF", 322.0, 134.0, "CT_TX", "GND"); cap("10nF", 336.0, 134.0, "CT_RX", "GND"); cap("1nF", 350.0, 134.0, "CT_TX", "CT_RX")
    return header

def main():
    header = build()
    keep_libs = list(LIBS.items())
    orig_syms = {}
    for path in (SRC_ORIG, ETH_ORIG):
        ot = open(path).read()
        ol = [a for a in split_top(ot) if ot[a[0]:a[0] + 12] == "(lib_symbols"][0]
        blk = ot[ol[0]:ol[1]]
        for s, e in split_top(blk):
            orig_syms.setdefault(re.match(r'\(symbol "([^"]+)"', blk[s:e])[1], blk[s:e])
    use = {}
    for lid, txt in keep_libs:
        if lid.split(":")[0] in ("Device", "J_TYPEC31M12", "D_USBLC6-2SC6", "P_LAN9500A", "T_HX1188NLT") or lid in PROJ_LIBID.values(): use[lid] = txt
    for need in ("power:GND", "power:VIN"):
        use[need] = orig_syms[need]
    body = header + "(lib_symbols\n" + "\n".join(use.values()) + "\n)\n" + "\n".join(ITEMS) + "\n)\n"
    return body

def install_libs():
    def sym_file(txt): return '(kicad_symbol_lib (version 20251024) (generator "pelican_build") (generator_version "10.0")\n' + txt + "\n)\n"
    for ln, txt in (("P_LAN9500A", LAN_TXT), ("T_HX1188NLT", XF_TXT), ("J_TYPEC31M12", _ra.replace('"J_TYPEC31M12:USB_C_RA"', '"USB_C_RA"'))):
        d = f"{HW2}/libraries/{ln}"; os.makedirs(d, exist_ok=True); open(f"{d}/{ln}.kicad_sym", "w").write(sym_file(txt))
    # footprint for the transformer (land pattern from Pulse HX1188NL drawing: 0.76 x 1.65, pitch 1.27, rows 10.16 outer)
    pads = []
    for i in range(8):
        x = -4.445 + 1.27 * i
        pads.append(f'\t(pad "{1+i}" smd rect (at {x:.3f} 4.255) (size 0.76 1.65) (layers "F.Cu" "F.Mask" "F.Paste") (uuid "{U()}"))')
        pads.append(f'\t(pad "{16-i}" smd rect (at {x:.3f} -4.255) (size 0.76 1.65) (layers "F.Cu" "F.Mask" "F.Paste") (uuid "{U()}"))')
    def ln_(x1, y1, x2, y2, layer, w): return f'\t(fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{U()}"))'
    g_ = []
    for (a, b, c, d) in ((-6.35, -3.55, 6.35, -3.55), (6.35, -3.55, 6.35, 3.55), (6.35, 3.55, -6.35, 3.55), (-6.35, 3.55, -6.35, -3.55)):
        g_.append(ln_(a, b, c, d, "F.Fab", 0.1))
    for (a, b, c, d) in ((-6.6, -5.3, 6.6, -5.3), (6.6, -5.3, 6.6, 5.3), (6.6, 5.3, -6.6, 5.3), (-6.6, 5.3, -6.6, -5.3)):
        g_.append(ln_(a, b, c, d, "F.CrtYd", 0.05))
    g_.append(ln_(-6.5, -3.7, 6.5, -3.7, "F.SilkS", 0.12)); g_.append(ln_(-6.5, 3.7, 6.5, 3.7, "F.SilkS", 0.12))
    g_.append(f'\t(fp_circle (center -6.9 5.6) (end -6.7 5.6) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{U()}"))')
    def fp_(n, v, x, y, layer, hide=False): return f'\t(property "{n}" "{v}" (at {x} {y} 0) (layer "{layer}") {"(hide yes) " if hide else ""}(uuid "{U()}") (effects (font (size 1 1) (thickness 0.15))))'
    fpt = ('(footprint "HX1188NL"\n\t(version 20240108)\n\t(generator "pcbnew")\n\t(generator_version "8.0")\n\t(layer "F.Cu")\n'
           '\t(descr "Pulse HX1188NL SMT-16 magnetics, land pattern from Pulse drawing PS-2005.001-F (pads 1-8 bottom row, 9-16 top row, pins 4/5/12/13 absent)")\n'
           + fp_("Reference", "REF**", 0, -6.4, "F.SilkS") + "\n" + fp_("Value", "HX1188NL", 0, 6.4, "F.Fab") + "\n" + fp_("Footprint", "", 0, 0, "F.Fab", True) + "\n" + fp_("Datasheet", "", 0, 0, "F.Fab", True)
           + "\n\t(attr smd)\n" + "\n".join(g_) + "\n" + "\n".join(pads) + "\n)\n")
    os.makedirs(f"{HW2}/libraries/T_HX1188NLT/footprints.pretty", exist_ok=True)
    open(f"{HW2}/libraries/T_HX1188NLT/footprints.pretty/HX1188NL.kicad_mod", "w").write(fpt)
    st = open(f"{HW2}/sym-lib-table").read()
    for ln in ("P_LAN9500A", "T_HX1188NLT", "J_TYPEC31M12"):
        if f'(name "{ln}")' not in st:
            st = st.rstrip()[:-1].rstrip() + "\n" + f'\t(lib (name "{ln}") (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{ln}/{ln}.kicad_sym") (options "") (descr ""))\n)\n'
    open(f"{HW2}/sym-lib-table", "w").write(st)
    ft = open(f"{HW2}/fp-lib-table").read()
    import shutil
    os.makedirs(f"{HW2}/libraries/J_TYPEC31M12/footprints.pretty", exist_ok=True)
    shutil.copy("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Connector_USB.pretty/USB_C_Receptacle_HRO_TYPE-C-31-M-12.kicad_mod", f"{HW2}/libraries/J_TYPEC31M12/footprints.pretty/USB_C_Receptacle_HRO_TYPE-C-31-M-12.kicad_mod")
    if '(name "J_TYPEC31M12")' not in ft:
        ft = ft.rstrip()[:-1].rstrip() + "\n" + '\t(lib (name "J_TYPEC31M12") (type "KiCad") (uri "${KIPRJMOD}/libraries/J_TYPEC31M12/footprints.pretty") (options "") (descr ""))\n)\n'
    if '(name "T_HX1188NLT")' not in ft:
        ft = ft.rstrip()[:-1].rstrip() + "\n" + '\t(lib (name "T_HX1188NLT") (type "KiCad") (uri "${KIPRJMOD}/libraries/T_HX1188NLT/footprints.pretty") (options "") (descr ""))\n)\n'
    open(f"{HW2}/fp-lib-table", "w").write(ft)

if __name__ == "__main__":
    body = main()
    if len(sys.argv) > 1 and sys.argv[1] == "--install":
        install_libs(); open(ETH_SHEET, "w").write(body)
        with open(f"{HW2}/scripts/rv1106_core_gen/lcsc_bridge.csv", "w") as f:
            f.write("LCSC,MPN,Value,Qty,Refs\n")
            for l, (mpn, refs, val) in sorted(BOM.items(), key=lambda kv: kv[1][1][0]): f.write(f'{l},{mpn},{val},{len(refs)},"{" ".join(refs)}"\n')
        print("installed bridge sheet")
    else:
        dest = sys.argv[1] if len(sys.argv) > 1 else "/tmp/eth_test.kicad_sch"; open(dest, "w").write(body); print("wrote", dest, len(ITEMS), "items")
