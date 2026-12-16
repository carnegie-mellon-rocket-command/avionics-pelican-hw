#!/usr/bin/env python3
"""Generate the RV1106G3-based Core page for pelican (avionics-pelican-hw-2).
Reads the ORIGINAL core sheet from git-less copy (SRC_ORIG), strips everything that belonged to the
Core1106 SoM (x <= 303.6) and appends the discrete RV1106G3 design."""
import re, sys, json, math, random, uuid, os
sys.path.insert(0, os.path.dirname(__file__))
from sx import split_top

HW2 = "/Users/rahimmalik/Developer/CMRC/avionics-pelican-hw-2"
SRC_ORIG = "/Users/rahimmalik/Developer/CMRC/avionics-pelican-hw/schematics/core_pelican.kicad_sch"
OUT = HW2 + "/schematics/core_pelican.kicad_sch"
PINS = json.load(open(os.path.join(os.path.dirname(__file__), "rv1106g3_pins.json")))
PINS["21"] = "RTC_XIN"
PINS["129"] = PINS.pop("E-PAD")
STOCK = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"

rng = random.Random(1106)
def U(): return str(uuid.UUID(int=rng.getrandbits(128), version=4))
PROJ = "pelican"
PATH = "/03ccc822-2fac-4029-af97-539e9460fe35/c2f7e557-87bd-48d4-8cf1-e69c1d4630c4"
G = 2.54

# ------------------------------------------------------------------ library symbols
def stock(libfile, name, newname):
    t = open(STOCK + libfile).read()
    for a, b in split_top(t):
        s = t[a:b]
        if s.startswith(f'(symbol "{name}"'):
            return s.replace(f'(symbol "{name}"', f'(symbol "{newname}"', 1)
    raise KeyError(name)

LIBS = {}      # lib_id -> text
for n in ("R", "C", "L", "FerriteBead", "Crystal", "Crystal_GND24", "D_Schottky"):
    LIBS["Device:" + n] = stock("Device.kicad_sym", n, "Device:" + n)
LIBS["power:PWR_FLAG"] = stock("power.kicad_sym", "PWR_FLAG", "power:PWR_FLAG")


PROJ_LIBS = HW2 + "/libraries"
def proj_symbol(libdir, symname):
    """extract one symbol from a project .kicad_sym, renamed '<libdir>:<symname>' for embedding in the schematic"""
    t = open(f"{PROJ_LIBS}/{libdir}/{libdir}.kicad_sym").read()
    for a, b in split_top(t):
        s = t[a:b]
        if s.startswith(f'(symbol "{symname}"'):
            return s.replace(f'(symbol "{symname}"', f'(symbol "{libdir}:{symname}"', 1)
    raise KeyError((libdir, symname))

def parse_geo_text(txt):
    """pins of body-style 1 for units 0/1 -> {1: [(num, x, y, ang)]}"""
    pins = []
    for a, b in split_top(txt):
        s = txt[a:b]
        m = re.match(r'\(symbol "[^"]*_(\d+)_(\d+)"', s)
        if not m: continue
        unit, style = int(m[1]), int(m[2])
        if style != 1 or unit not in (0, 1): continue
        for pa, pb in split_top(s):
            ps = s[pa:pb]
            if not ps.startswith("(pin "): continue
            at = re.search(r'\(at ([-\d.]+) ([-\d.]+) (\d+)\)', ps)
            num = re.search(r'\(number "([^"]*)"', ps)
            pins.append((num[1], float(at[1]), float(at[2]), int(at[3])))
    return {1: pins}

PROJ_PARTS = {   # key -> (libdir, symbol)
    "R": ("R_RC0402FR", "RC0402FR-0710KL"),
    "C100n": ("C_GRM155R71C104KA88D", "GRM155R71C104KA88D"),
    "C1u": ("C_GRM155R61A105KE15D", "GRM155R61A105KE15D"),
    "C10u": ("C_GRM155R61A106ME11D", "GRM155R61A106ME11D"),
    "C4u7": ("C_GRM188R61A475KE15D", "GRM188R61A475KE15D"),
    "C22u": ("C_GRM188R61A226ME15D", "GRM188R61A226ME15D"),
    "L": ("L_FHD4020S-1R0MT", "FHD4020S-1R0MT"),
}
PROJ_LIBID = {}
for _k, (_lib, _sym) in PROJ_PARTS.items():
    _txt = proj_symbol(_lib, _sym)
    _lid = f"{_lib}:{_sym}"
    PROJ_LIBID[_k] = _lid
    LIBS[_lid] = _txt

def font(sz=1.27, hide=False):
    return f'(effects (font (size {sz} {sz})){" (hide yes)" if hide else ""})'

def libprop(name, val, x, y, hide=True, rot=0):
    return (f'(property "{name}" "{val}" (at {x} {y} {rot}) (show_name no) (do_not_autoplace no)'
            f'{" (hide yes)" if hide else ""} {font()})')

def pin_txt(num, name, typ, x, y, ang, length=G, hide_name=False):
    return (f'(pin {typ} line (at {x} {y} {ang}) (length {length}) '
            f'(name "{name}" {font()}) (number "{num}" {font()}))')

def make_symbol(libname, ref, value, units, footprint="", datasheet="", desc="", pin_offset=1.016):
    """units: {n: dict(w,h,title,left=[(num,name,type)], right=[...], bottom=[...], top=[...])}
    Box origin is top-left (0,0) in SCHEMATIC orientation; symbol coords are y-up so box spans y 0..-h.
    Returns (text, geometry) where geometry[unit] = [(num, x, y, angle)] in symbol coords."""
    geo = {}
    body = []
    for u, d in units.items():
        w, h = d["w"], d["h"]
        items = [f'(rectangle (start 0 0) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))']
        if d.get("title"):
            items.append(f'(text "{d["title"]}" (at {w/2} {-1.0} 0) (effects (font (size 1.27 1.27) bold)))')
        g = []
        for i, (num, name, typ) in enumerate(d.get("left", [])):
            y = -G * (i + 2) if not d.get("left_y") else -d["left_y"][i]
            items.append(pin_txt(num, name, typ, -G, y, 0)); g.append((num, -G, y, 0))
        for i, (num, name, typ) in enumerate(d.get("right", [])):
            y = -G * (i + 2) if not d.get("right_y") else -d["right_y"][i]
            items.append(pin_txt(num, name, typ, w + G, y, 180)); g.append((num, w + G, y, 180))
        for i, (num, name, typ) in enumerate(d.get("bottom", [])):
            x = G * (i + 1)
            items.append(pin_txt(num, name, typ, x, -h - G, 90)); g.append((num, x, -h - G, 90))
        for i, (num, name, typ) in enumerate(d.get("top", [])):
            x = G * (i + 1)
            items.append(pin_txt(num, name, typ, x, G, 270)); g.append((num, x, G, 270))
        geo[u] = g
        body.append(f'(symbol "{libname}_{u}_1" ' + " ".join(items) + ")")
    txt = (f'(symbol "{libname}" (pin_names (offset {pin_offset})) (exclude_from_sim no) (in_bom yes) (on_board yes) '
           f'(in_pos_files yes) (duplicate_pin_numbers_are_jumpers no) '
           + libprop("Reference", ref, 0, 3.0, hide=False)
           + libprop("Value", value, 0, -1.0 - max(d["h"] for d in units.values()) - 5.5, hide=False)
           + libprop("Footprint", footprint, 0, 0) + libprop("Datasheet", datasheet, 0, 0)
           + libprop("Description", desc, 0, 0)
           + " " + " ".join(body) + " (embedded_fonts no))")
    return txt, geo

# ---- RV1106G3 (5 units) ---------------------------------------------------------------
def gpio_tok(full):
    m = re.search(r'GPI[O]?(\d)_([A-D]\d)', full)
    return f"GPIO{m[1]}_{m[2]}" if m else None

USED = {  # pin -> (net, shown function, scope)  scope: G=global label, L=local label
    123: ("CSI_D1_N", "MIPI_RX_D1N", "G"), 124: ("CSI_D1_P", "MIPI_RX_D1P", "G"),
    125: ("CSI_CLK_N", "MIPI_RX_CK0N", "G"), 126: ("CSI_CLK_P", "MIPI_RX_CK0P", "G"),
    127: ("CSI_D0_N", "MIPI_RX_D0N", "G"), 128: ("CSI_D0_P", "MIPI_RX_D0P", "G"),
    9: ("CAM_RST_N", "GPIO", "G"), 8: ("CAM_I2C_SDA", "I2C3_SDA_M2", "G"),
    6: ("CAM_I2C_SCL", "I2C3_SCL_M2", "G"), 2: ("CAM_MCLK", "MIPI_CLK0_OUT", "G"),
    25: ("USB_DET", "USB_VBUSDET", "G"), 26: ("USB_N", "USB_DM", "G"), 27: ("USB_P", "USB_DP", "G"),
    23: ("RECOVERY", "SARADC_IN0", "L"), 22: ("VBAT_SNS", "SARADC_IN1", "G"),
    32: ("MIC_BIAS", "CODEC_MICBIAS", "G"), 33: ("MIC0_N", "CODEC_MIC0N", "G"), 34: ("MIC0_P", "CODEC_MIC0P", "G"),
    11: ("SDMMC_DET", "SDMMC0_DET", "G"), 14: ("SDMMC_D0", "SDMMC0_D0", "G"), 12: ("SDMMC_D1", "SDMMC0_D1", "G"),
    18: ("SDMMC_D2", "SDMMC0_D2", "G"), 17: ("SDMMC_D3", "SDMMC0_D3", "G"),
    16: ("SDMMC_CMD", "SDMMC0_CMD", "G"), 15: ("SDMMC_CLK", "SDMMC0_CLK", "G"),
    58: ("UART_RX", "UART0_RX_M0", "L"), 59: ("UART_TX", "UART0_TX_M0", "L"),
    79: ("JTAG_TCK", "JTAG_CPU_TCK_M1", "L"), 80: ("JTAG_TMS", "JTAG_CPU_TMS_M1", "L"),
    66: ("RESET_N", "nPOR", "L"),
    97: ("ETH_RX_N", "ETH_PHY_RXN", "G"), 98: ("ETH_RX_P", "ETH_PHY_RXP", "G"),
    99: ("ETH_TX_N", "ETH_PHY_TXN", "G"), 100: ("ETH_TX_P", "ETH_PHY_TXP", "G"),
    84: ("LED_REC", "GPIO", "G"), 86: ("BRIDGE_RST", "GPIO", "G"),
    83: ("LED_BAT", "GPIO", "G"), 90: ("LED_HEALTH", "GPIO", "G"), 91: ("LED_ALIVE", "GPIO", "G"),
    110: ("CHG_STAT_N", "GPIO", "G"), 111: ("CHG_IN_VLD_N", "GPIO", "G"), 112: ("PWR_SRC_STAT", "GPIO", "G"),
    113: ("SW_STAT_N", "GPIO", "G"), 114: ("PWR_HOLD", "GPIO", "G"),
    48: ("FSPI_CLK_SOC", "FSPI_CLK", "L"), 47: ("FSPI_CS0", "FSPI_CS0", "L"), 41: ("FSPI_D0", "FSPI_D0", "L"),
    42: ("FSPI_D1", "FSPI_D1", "L"), 44: ("FSPI_D2", "FSPI_D2", "L"), 39: ("FSPI_D3", "FSPI_D3", "L"),
}
# supply / analog pins: pin -> (display name, net, kind)   kind: P=power rail global label, N=local net
SUPPLY = {
    1: ("MIPI_AVDD1V8", "MIPI_AVDD1V8", "N"), 10: ("DVDD_1", "VDD_0V9", "P"), 51: ("DVDD_2", "VDD_0V9", "P"),
    54: ("DVDD_3", "VDD_0V9", "P"), 55: ("DVDD_4", "VDD_0V9", "P"), 82: ("DVDD_5", "VDD_0V9", "P"),
    103: ("DVDD_6", "VDD_0V9", "P"), 116: ("DVDD_7", "VDD_0V9", "P"), 71: ("PLL_DVDD0V9", "VDD_0V9", "P"),
    67: ("PMU_DVDD0V9", "VDD_0V9", "P"), 115: ("CPU_DVDD", "VDD_ARM", "P"),
    13: ("VCCIO4 (GPIO4_VCC)", "VCC_3V3", "P"), 43: ("VCCIO3 (GPIO3_VCC)", "VCC_3V3", "P"),
    81: ("VCCIO1_VCC3V3", "VCC_3V3", "P"), 88: ("VCCIO6 (GPIO6_VCC)", "VCC_3V3", "P"),
    108: ("VCCIO5 (GPIO5_VCC)", "VCC_3V3", "P"), 61: ("PMU_VCC3V3", "VCC_3V3", "P"),
    28: ("USB_AVDD3V3", "VCC_3V3", "P"), 19: ("RTC_AVDD3V3", "RTC_AVDD3V3", "N"),
    101: ("ETH_AVDD3V3", "AVDD3V3_ETH", "N"), 24: ("SARADC_USB_AVDD1V8", "AVDD1V8_USB", "N"),
    31: ("CODEC_AVDD1V8", "VCC1V8_CODEC", "N"), 70: ("OSC/PLL_AVDD1V8", "AVDD1V8_OSC", "N"),
    96: ("OTP/ETH/TSADC_AVDD1V8", "AVDD1V8_OSC", "N"), 53: ("DDR_PLL_AVDD1V8", "VCC_1V8", "P"),
    49: ("DDR_VDDQ_1", "VCC_DDR", "P"), 50: ("DDR_VDDQ_2", "VCC_DDR", "P"), 56: ("DDR_VDDQ_3", "VCC_DDR", "P"),
    57: ("TVSS", "GND", "P"), 129: ("VSS (E-PAD)", "GND", "P"), 37: ("CODEC_AVSS", "AGND_CODEC", "N"),
}
ANALOG = {  # non-supply, non-GPIO analog pins on unit 1 right side
    68: ("OSC_XIN", "XIN24", "L"), 69: ("OSC_XOUT", "XOUT24", "L"), 21: ("RTC_XIN", "XIN32K", "L"),
    20: ("RTC_XOUT", "XOUT32K", "L"), 30: ("CODEC_VCM", "CODEC_VCM", "L"), 52: ("DRAM_ZQ", "DRAM_ZQ", "L"),
    102: ("ETH_EXTR", "ETH_EXTR", "L"),
}
NC_ANALOG = {29: "CODEC_LINEOUT", 35: "CODEC_MIC1N", 36: "CODEC_MIC1P"}

def short(num):
    num = int(num)
    full = PINS[str(num)]
    if num in USED:
        fn = USED[num][1]
        g = gpio_tok(full)
        return f"{g}/{fn}" if (g and fn != "GPIO") else (g or full) if fn == "GPIO" else fn
    g = gpio_tok(full)
    first = full.split("/")[0]
    return f"{g}/{first}" if g and not full.startswith("GPIO") else (g or full)

def ptype(num):
    if num in SUPPLY: return "power_in"
    if num in ANALOG or num in NC_ANALOG: return "passive"
    return "bidirectional"

UNIT_DEF = {
    1: dict(title="RV1106G3 - Power / Analog / OSC / USB / CODEC / ETH", w=50.8),
    2: dict(title="RV1106G3 - GPIO0 PMU / GPIO1 (VCCIO1, 3.3V)", w=45.72),
    3: dict(title="RV1106G3 - GPIO1/GPIO2 (VCCIO5/6, 3.3V)", w=45.72),
    4: dict(title="RV1106G3 - MIPI CSI / VI (VCCIO7, 1.8V)", w=45.72),
    5: dict(title="RV1106G3 - SDMMC0 / FSPI / SARADC (VCCIO3/4)", w=45.72),
}
U1_LEFT = [10, 51, 54, 55, 82, 103, 116, 71, 67, 115, 53, 49, 50, 56, 1, 70, 96, 31, 101, 24, 28, 19, 61, 13, 43, 81, 88, 108, 37, 57, 129]
U1_RIGHT = [68, 69, 21, 20, 66, 25, 26, 27, 30, 34, 33, 32, 29, 35, 36, 97, 98, 99, 100, 102, 52]
U2_RIGHT = [58, 59, 60, 62, 63, 64, 65, 72, 73, 74, 75, 76, 77, 78, 79, 80]
U3_RIGHT = [83, 84, 85, 86, 87, 89, 90, 91, 92, 93, 94, 95, 104, 105, 106, 107, 109, 110, 111, 112, 113, 114]
U4_RIGHT = [128, 127, 126, 125, 124, 123, 122, 121, 120, 119, 118, 117, 2, 6, 8, 9, 3, 4, 5, 7]
U5_RIGHT = [15, 16, 14, 12, 18, 17, 11, 48, 47, 41, 42, 44, 39, 40, 38, 45, 46, 23, 22]
ALLU = {1: (U1_LEFT, U1_RIGHT), 2: ([], U2_RIGHT), 3: ([], U3_RIGHT), 4: ([], U4_RIGHT), 5: ([], U5_RIGHT)}
assert sorted(sum([l + r for l, r in ALLU.values()], [])) == sorted(int(k) for k in PINS), "pin coverage"

def supply_name(n):
    return SUPPLY[n][0] if n in SUPPLY else None

def rv_units():
    units = {}
    for u, (L, R) in ALLU.items():
        d = dict(UNIT_DEF[u])
        n = max(len(L), len(R))
        d["h"] = (n + 2) * G
        d["left"] = [(str(p), supply_name(p), ptype(p)) for p in L]
        def rname(p):
            if p in ANALOG: return ANALOG[p][0]
            if p in NC_ANALOG: return NC_ANALOG[p]
            if p in SUPPLY: return SUPPLY[p][0]
            return short(p)
        d["right"] = [(str(p), rname(p), ptype(p)) for p in R]
        if u == 1:
            d["left"] = [(str(p), supply_name(p), "power_in") for p in L]
        units[u] = d
    return units

RV_TXT, RV_GEO = make_symbol("RV1106G3", "U", "RV1106G3", rv_units(),
    footprint="P_RV1106G3:QFN-128-1EP_12.3x12.3mm_P0.35mm",
    datasheet="https://github.com/LuckfoxTECH/Luckfox-Pico-docs/raw/main/Docs/datasheets/Rockchip_RV1106_Datasheet_V2.2-20260602.pdf",
    desc="Rockchip RV1106G3, Cortex-A7 + NPU, 2Gb DDR3L in package, QFN128 12.3x12.3 P0.35 (datasheet pin table)")
LIBS["P_RV1106G3:RV1106G3"] = RV_TXT.replace('(symbol "RV1106G3"', '(symbol "P_RV1106G3:RV1106G3"', 1)

# ---- EA3036C triple buck -------------------------------------------------------------
BUCK_TXT, BUCK_GEO = make_symbol("EA3036C", "U", "EA3036C", {1: dict(
    title="EA3036C 3-ch buck", w=22.86, h=30.48,
    left=[("10", "VIN1", "power_in"), ("7", "VIN2", "power_in"), ("19", "VIN3", "power_in"), ("16", "VCC", "power_in"),
          ("9", "EN1", "input"), ("8", "EN2", "input"), ("18", "EN3", "input")],
    right=[("11", "LX1", "passive"), ("14", "FB1", "input"), ("6", "LX2", "passive"), ("3", "FB2", "input"),
           ("20", "LX3", "passive"), ("2", "FB3", "input")],
    right_y=[G, 2 * G, 4 * G, 5 * G, 7 * G, 8 * G],
    left_y=[G, 2 * G, 3 * G, 4 * G, 6 * G, 7 * G, 8 * G],
    bottom=[("12", "GND1", "power_in"), ("13", "GND1", "power_in"), ("4", "GND2", "power_in"), ("5", "GND2", "power_in"),
            ("1", "GND3", "power_in"), ("17", "AGND", "power_in"), ("15", "AGND", "power_in"), ("21", "EP", "power_in")]
)}, footprint="Package_DFN_QFN:QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm",
    desc="3-channel synchronous buck, FB 0.6V (as used on Luckfox Core1106). VERIFY package/footprint")
LIBS["P_EA3036C:EA3036C"] = BUCK_TXT.replace('(symbol "EA3036C"', '(symbol "P_EA3036C:EA3036C"', 1)

DDR_TXT, DDR_GEO = make_symbol("TLV62569DBVR", "U", "TLV62569DBVR", {1: dict(
    title="TLV62569 2A buck", w=15.24, h=12.7,
    left=[("4", "VIN", "power_in"), ("1", "EN", "input")],
    right=[("3", "SW", "passive"), ("5", "FB", "input")],
    bottom=[("2", "GND", "power_in")])},
    footprint="Package_TO_SOT_SMD:SOT-23-5", datasheet="https://www.ti.com/lit/ds/symlink/tlv62569.pdf",
    desc="TI TLV62569DBVR 2.5-5.5V 2A buck, adjustable from 0.6V (FB=0.6V), SOT-23-5. Pins: EN1 GND2 SW3 VIN4 FB5")
LIBS["P_TLV62569DBVR:TLV62569DBVR"] = DDR_TXT.replace('(symbol "TLV62569DBVR"', '(symbol "P_TLV62569DBVR:TLV62569DBVR"', 1)

NAND_TXT, NAND_GEO = make_symbol("W25N01GVZEIG", "U", "W25N01GVZEIG", {1: dict(
    title="W25N01GV 1Gb SPI NAND", w=22.86, h=20.32,
    left=[("1", "/CS", "input"), ("6", "CLK", "input"), ("5", "DI(IO0)", "bidirectional"), ("2", "DO(IO1)", "bidirectional"),
          ("3", "/WP(IO2)", "bidirectional"), ("7", "/HOLD(IO3)", "bidirectional")],
    top=[("8", "VCC", "power_in")], bottom=[("4", "GND", "power_in")])},
    footprint="Package_SON:WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm", desc="3.3V 1Gbit SPI NAND (boot flash). VERIFY on Rockchip supported-flash list")
LIBS["P_W25N01GVZEIG:W25N01GVZEIG"] = NAND_TXT.replace('(symbol "W25N01GVZEIG"', '(symbol "P_W25N01GVZEIG:W25N01GVZEIG"', 1)

GEO = {"P_RV1106G3:RV1106G3": RV_GEO, "P_EA3036C:EA3036C": BUCK_GEO, "P_TLV62569DBVR:TLV62569DBVR": DDR_GEO,
       "P_W25N01GVZEIG:W25N01GVZEIG": NAND_GEO}

def parse_stock_geo(lib_id):
    s = re.sub(r'\s+', ' ', LIBS[lib_id])
    out = []
    for m in re.finditer(r'\(pin (\w+) (\w+) \(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(length ([\d.]+)\)(?: \(hide yes\))? \(name "[^"]*" .*?\) \(number "([^"]*)"', s):
        out.append((m[7], float(m[3]), float(m[4]), int(float(m[5]))))
    return {1: out}
for lid in ("Device:R", "Device:C", "Device:L", "Device:FerriteBead", "Device:Crystal", "Device:Crystal_GND24",
            "Device:D_Schottky", "power:PWR_FLAG"):
    GEO[lid] = parse_stock_geo(lid)
for _lid in PROJ_LIBID.values():
    GEO[_lid] = parse_geo_text(LIBS[_lid])
GEO["power:VIN"] = {1: [("1", 0, 0, 90)]}
GEO["power:GND"] = {1: [("1", 0, 0, 270)]}

# ------------------------------------------------------------------ emit helpers
ITEMS = []        # schematic body strings
REFC = {"C": 302, "R": 305, "L": 300, "FB": 300, "D": 300, "PWR": 300}
def nref(k):
    REFC[k] += 1
    return f"{k}{REFC[k]}" if k != "PWR" else f"#PWR{REFC[k]}"


# value -> (LCSC, MPN)   (picked from the JLCPCB parts database, 2026-12-14; see lcsc_picks.csv)
LCSC_R = {"0R": ("C17168", "0402WGF0000TCE"), "1R": ("C25086", "0402WGF100KTCE"), "22R": ("C25092", "0402WGF220JTCE"),
          "100R": ("C25076", "0402WGF1000TCE"), "240R": ("C114755", "RC0402FR-07240RL"), "1M": ("C26083", "0402WGF1004TCE"),
          "6.04K": ("C97819", "RC0402FR-076K04L"), "9.1K": ("C25926", "0402WGF9101TCE"), "10K": ("C25744", "0402WGF1002TCE"),
          "40.2K": ("C25893", "0402WGF4022TCE"), "47K": ("C25792", "0402WGF4702TCE"), "100K": ("C25741", "0402WGF1003TCE"),
          "127K": ("C25751", "0402WGF1273TCE"), "200K": ("C25764", "0402WGF2003TCE")}
LCSC_C = {  # value -> (symbol key, LCSC, MPN)
    "100nF": ("C100n", "C1525", "CL05B104KO5NNNC"), "1uF": ("C1u", "C52923", "CL05A105KA5NQNC"),
    "10uF": ("C10u", "C408132", "GRM155R61A106ME11D"), "4.7uF": ("C4u7", "C19666", "CL10A475KO8NNNC"),
    "22uF": ("C22u", "C84419", "GRM188R61A226ME15D"),
    "18pF": ("C100n", "C1549", "0402CG180J500NT"), "220pF": ("C100n", "C71693", "GRM1555C1H221JA01D"),
    "6.8pF": ("C100n", "C1576", "0402CG6R8C500NT"), "10nF": ("C100n", "C15195", "CL05B103KO5NNNC")}
FB_LCSC = ("C76891", "BLM15PD121SN1D")
BOM = {}          # (lcsc) -> [mpn, [refs], value]
def bom(ref, value, lcsc, mpn):
    e = BOM.setdefault(lcsc, [mpn, [], value]); e[1].append(ref)

def sn(v):
    return round(round(v / 1.27) * 1.27, 4)

def esc(s): return s.replace('"', '\\"')
def sprop(name, val, x, y, rot=0, hide=False, just=None):
    j = f" (justify {just})" if just else ""
    return (f'(property "{name}" "{esc(val)}" (at {round(x,4)} {round(y,4)} {rot}) {"(hide yes) " if hide else ""}'
            f'(show_name no) (do_not_autoplace no) (effects (font (size 1.27 1.27)){j}))')

def xform(x, y, rot, px, py):
    a = math.radians(rot)
    rx = px * math.cos(a) - py * math.sin(a)
    ry = px * math.sin(a) + py * math.cos(a)
    return (round(x + rx, 4), round(y - ry, 4))

OUTVEC = {0: (-1, 0), 90: (0, -1), 180: (1, 0), 270: (0, 1)}   # symbol coords (y up)
def outdir(rot, ang):
    ox, oy = OUTVEC[ang % 360]
    a = math.radians(rot)
    rx = ox * math.cos(a) - oy * math.sin(a)
    ry = ox * math.sin(a) + oy * math.cos(a)
    return (int(round(rx)), int(round(-ry)))

def wire(a, b):
    ITEMS.append(f'(wire (pts (xy {round(a[0],4)} {round(a[1],4)}) (xy {round(b[0],4)} {round(b[1],4)})) '
                 f'(stroke (width 0) (type default)) (uuid "{U()}"))')

GLOBAL_NETS = set()
def label(net, pt, d, scope="L"):
    rot = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[d]
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[rot]
    if scope == "G":
        ITEMS.append(f'(global_label "{net}" (shape bidirectional) (at {pt[0]} {pt[1]} {rot}) (fields_autoplaced yes) '
                     f'(effects (font (size 1.27 1.27)) (justify {"left" if rot in (0,90) else "right"})) (uuid "{U()}") '
                     f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {pt[0]} {pt[1]} 0) (hide yes) (show_name no) '
                     f'(do_not_autoplace no) (effects (font (size 1.27 1.27)))))')
    else:
        ITEMS.append(f'(label "{net}" (at {pt[0]} {pt[1]} {rot}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{U()}"))')

def noconnect(pt):
    ITEMS.append(f'(no_connect (at {round(pt[0],4)} {round(pt[1],4)}) (uuid "{U()}"))')

def text(s, x, y, sz=2.54, bold=False):
    ITEMS.append(f'(text "{esc(s)}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {sz} {sz}){" bold" if bold else ""}) '
                 f'(justify left bottom)) (uuid "{U()}"))')

def rect(x0, y0, x1, y1):
    ITEMS.append(f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.508) (type default)) (fill (type none)) (uuid "{U()}"))')

def inst(lib_id, ref, value, x, y, rot=0, unit=1, fp="", hide_ref=False, hide_val=False, ref_pos=None, val_pos=None,
         extra=(), pins=None, ds="", just_ref=None, just_val=None, ref_rot=0, val_rot=0, dnp=False):
    x, y = sn(x), sn(y)
    geo = GEO[lib_id][unit]
    pnums = pins or [g[0] for g in geo]
    rp = ref_pos or (x + 2.5, y - 1.0)
    vp = val_pos or (x + 2.5, y + 1.5)
    s = (f'(symbol (lib_id "{lib_id}") (at {x} {y} {rot}) (unit {unit}) (body_style 1) (exclude_from_sim no) (in_bom yes) '
         f'(on_board yes) (in_pos_files yes) (dnp {"yes" if dnp else "no"}) (uuid "{U()}") '
         + sprop("Reference", ref, rp[0], rp[1], ref_rot, hide_ref, just_ref)
         + sprop("Value", value, vp[0], vp[1], val_rot, hide_val, just_val)
         + sprop("Footprint", fp, x, y, 0, True) + sprop("Datasheet", ds, x, y, 0, True))
    for k, v in extra:
        s += sprop(k, v, x, y, 0, True)
    s += " " + " ".join(f'(pin "{p}" (uuid "{U()}"))' for p in pnums)
    s += f' (instances (project "{PROJ}" (path "{PATH}" (reference "{ref}") (unit {unit}))))'
    s += ")"
    ITEMS.append(s)
    return geo

def pin_end(lib_id, unit, num, x, y, rot):
    x, y = sn(x), sn(y)
    for (n, px, py, ang) in GEO[lib_id][unit]:
        if n == str(num):
            return xform(x, y, rot, px, py), outdir(rot, ang)
    raise KeyError((lib_id, num))

RAILS = {"VCC_3V3", "VCC_1V8", "VCC_5V0"}   # only these three rails leave the Core sheet; everything else is local
GLOBAL_SIGNALS = set(v[0] for v in USED.values() if v[2] == "G")
FLAGS = []

def sympwr(kind, net, pt, hide_val=False):
    lib = "power:GND" if kind == "GND" else "power:VIN"
    ref = nref("PWR")
    vy = pt[1] + (3.81 if kind == "GND" else -3.556)
    inst(lib, ref, net, pt[0], pt[1], 0, fp="", hide_ref=True, hide_val=hide_val, val_pos=(pt[0], vy),
         ref_pos=(pt[0], pt[1]), extra=[("Description", f'Power symbol creates global label name "{net}"')],
         pins=["1"])

def attach(net, pt, d, stub=G, scope=None, gnd_hide=True):
    """connect a pin end at pt (outward dir d) to a net."""
    if net == "GND" and d == (0, 1):
        sympwr("GND", "GND", pt, hide_val=gnd_hide); return
    if net == "GND":                       # sideways pin: short stub, then a GND symbol hanging off the end
        end = (round(pt[0] + d[0] * stub, 4), round(pt[1] + d[1] * stub, 4))
        wire(pt, end); sympwr("GND", "GND", end, hide_val=gnd_hide); return
    if net in RAILS and d == (0, -1):
        sympwr("PWR", net, pt); return
    end = (round(pt[0] + d[0] * stub, 4), round(pt[1] + d[1] * stub, 4))
    wire(pt, end)
    sc = scope or ("G" if (net in RAILS or net == "GND" or net in GLOBAL_SIGNALS) else "L")
    label(net, end, d, sc)

def two_pin(lib, ref, value, cx, cy, fp, extra, rot=90, ref_pos=None, val_pos=None, dnp=False):
    """place a 2-pin symbol with its pin midpoint at (cx, cy); returns (pin1_pt, pin1_dir, pin2_pt, pin2_dir)"""
    cx, cy = sn(cx), sn(cy)
    p1 = pin_end(lib, 1, "1", 0, 0, rot); p2 = pin_end(lib, 1, "2", 0, 0, rot)
    mx = (p1[0][0] + p2[0][0]) / 2; my = (p1[0][1] + p2[0][1]) / 2
    ox, oy = sn(cx - mx), sn(cy - my)
    inst(lib, ref, value, ox, oy, rot, fp=fp, ref_pos=ref_pos or (cx + 1.9, cy), val_pos=val_pos or (cx + 3.6, cy),
         ref_rot=0, val_rot=0, just_ref="", just_val="", extra=extra, dnp=dnp)
    a = pin_end(lib, 1, "1", ox, oy, rot); b = pin_end(lib, 1, "2", ox, oy, rot)
    top, bot = (a, b) if a[0][1] <= b[0][1] else (b, a)      # geometric: smaller screen-y is the upper pin
    return top[0], top[1], bot[0], bot[1]

def comp(kind, value):
    """-> (lib_id, footprint, extra props, desc) for R / C / L / FB values using project libraries + LCSC"""
    if kind == "R":
        l, m = LCSC_R[value]
        return (PROJ_LIBID["R"], "R_RC0402FR:R_RC0402FR", [("LCSC Part #", l), ("MPN", m)], l, m)
    if kind == "C":
        key, l, m = LCSC_C[value]
        lib, sym = PROJ_PARTS[key]
        return (PROJ_LIBID[key], f"{lib}:{lib}", [("LCSC Part #", l), ("MPN", m)], l, m)
    if kind == "L":
        return (PROJ_LIBID["L"], "L_FHD4020S-1R0MT:L_FHD4020S-1R0MT", [("LCSC Part #", "C602028"), ("MPN", "FHD4020S-1R0MT")], "C602028", "FHD4020S-1R0MT")
    if kind == "FB":
        return ("Device:FerriteBead", "Inductor_SMD:L_0402_1005Metric",
                [("LCSC Part #", FB_LCSC[0]), ("MPN", FB_LCSC[1]), ("Description", "120R @100MHz ferrite bead")], FB_LCSC[0], FB_LCSC[1])
    raise KeyError(kind)

def part(kind, value, x, y, top, bot, rot=90, fp=None, lib=None, hide_ref=False, vert_text=True, extra=(), dnp=False):
    value = value.replace(" 1%", "")
    lib, footprint, ex, lcsc, mpn = comp(kind, value)
    ref = nref(kind)
    if not dnp: bom(ref, value, lcsc, mpn)
    p1, d1, p2, d2 = two_pin(lib, ref, value, x, y, footprint, list(ex) + list(extra), dnp=dnp)
    attach(top, p1, d1)
    attach(bot, p2, d2)
    return ref


def jumper_dnp(ref, x, y, top, bot, desc):
    """0402 do-not-populate bridge between two nets (uses the project 0R footprint, no LCSC part)"""
    lib = PROJ_LIBID["R"]
    p1, d1, p2, d2 = two_pin_dnp(lib, ref, "DNP", x, y, "R_RC0402FR:R_RC0402FR", [("Description", desc)])
    attach(top, p1, d1); attach(bot, p2, d2)

def two_pin_dnp(lib, ref, value, cx, cy, fp, extra, rot=90):
    cx, cy = sn(cx), sn(cy)
    p1 = pin_end(lib, 1, "1", 0, 0, rot); p2 = pin_end(lib, 1, "2", 0, 0, rot)
    mx = (p1[0][0] + p2[0][0]) / 2; my = (p1[0][1] + p2[0][1]) / 2
    ox, oy = sn(cx - mx), sn(cy - my)
    inst(lib, ref, value, ox, oy, rot, fp=fp, ref_pos=(cx + 1.9, cy), val_pos=(cx + 3.6, cy), ref_rot=0, val_rot=0,
         just_ref="", just_val="", extra=extra, dnp=True)
    a = pin_end(lib, 1, "1", ox, oy, rot); b = pin_end(lib, 1, "2", ox, oy, rot)
    top, bot = (a, b) if a[0][1] <= b[0][1] else (b, a)
    return top[0], top[1], bot[0], bot[1]

def bank(x, y, rail, caps, title=None, local=False):
    """row of decoupling caps sharing a top rail and GND."""
    x, y = sn(x), sn(y)
    n = len(caps); SP = 7.62
    if title: text(title, x - 2.54, y - 10.5, 1.6)
    tops = []; bots = []
    for i, v in enumerate(caps):
        lib, footprint, ex, lcsc, mpn = comp("C", v)
        ref = nref("C"); bom(ref, v, lcsc, mpn)
        p1, d1, p2, d2 = two_pin(lib, ref, v, x + SP * i, y, footprint, ex)
        tops.append(p1); bots.append(p2)
    for i in range(n - 1):
        wire(tops[i], tops[i + 1]); wire(bots[i], bots[i + 1])
    for i in range(1, n - 1):
        ITEMS.append(f'(junction (at {tops[i][0]} {tops[i][1]}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
        ITEMS.append(f'(junction (at {bots[i][0]} {bots[i][1]}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
    attach(rail, tops[0], (0, -1))
    attach("GND", bots[0], (0, 1))

def flag(net, x, y):
    """PWR_FLAG on a net: label at (x,y-2.54) via wire, flag below."""
    x, y = sn(x), sn(y)
    wire((x, y - G), (x, y))
    label(net, (x, y - G), (0, -1), "G" if (net in RAILS) else "L")
    ref = nref("PWR")
    inst("power:PWR_FLAG", ref, "PWR_FLAG", x, y, 180, hide_ref=True, hide_val=True, ref_pos=(x, y), val_pos=(x + 1.5, y + 3.5), pins=["1"])

# ------------------------------------------------------------------ build
def ic(lib, ref, value, x, y, netmap, unit=1, fp="", stub=G, ref_pos=None, val_pos=None, extra=()):
    inst(lib, ref, value, x, y, 0, unit=unit, fp=fp, ref_pos=ref_pos or (x, y - 3.0), val_pos=val_pos or (x, y - 1.2),
         just_ref="left", just_val="left", extra=extra, pins=[g[0] for g in GEO[lib][unit]])
    for num, net in netmap.items():
        pe, d = pin_end(lib, unit, num, x, y, 0)
        if net is None: noconnect(pe)
        else: attach(net, pe, d, stub=stub)

def _old_channel(x0, y, lx, out, fb, ind_val, rtop, rbot, cff, caps, ftitle):
    """one buck output: L (LX->OUT), divider, feed-forward cap and output caps"""
    text(ftitle, x0 - 2.54, y - 15.5, 1.6)
    part("L", ind_val, x0, y, lx, out, vert_text=True, extra=[("Description", "1uH 4020 (EA3036C allows 1.0-2.2uH)")])
    part("R", rtop, x0 + 10.2, y, out, fb, vert_text=True)
    part("R", rbot, x0 + 20.4, y, fb, "GND", vert_text=True)
    part("C", cff, x0 + 30.6, y, out, fb, vert_text=True)
    bank(x0 + 40.8, y, out, caps)
    flag(out, x0 + 40.8 + 7.62 * len(caps) + 1.0, y)

def filt(x, y, ferrite, src, dst, caps, title):
    text(title, x - 2.54, y - 14.0, 1.4)
    if ferrite: part("FB", "BLM15PD121SN1", x, y, src, dst, vert_text=True, extra=[("Description", "120R @100MHz ferrite bead")])
    else: part("R", "1R", x, y, src, dst, vert_text=True)
    bank(x + 12.7, y, dst, caps)
    flag(dst, x + 12.7 + 7.62 * len(caps) + 1.0, y)

def ic(lib, ref, value, x, y, netmap, unit=1, fp="", stub=G, ref_pos=None, val_pos=None, extra=(), lcsc=None):
    if lcsc:
        extra = list(extra) + [("LCSC Part #", lcsc[0]), ("MPN", lcsc[1])]
        bom(ref, value, lcsc[0], lcsc[1])
    inst(lib, ref, value, x, y, 0, unit=unit, fp=fp, ref_pos=ref_pos or (x, y - 3.0), val_pos=val_pos or (x, y - 1.2),
         just_ref="left", just_val="left", extra=extra, pins=[g[0] for g in GEO[lib][unit]])
    for num, net in netmap.items():
        pe, d = pin_end(lib, unit, num, x, y, 0)
        if net is None: noconnect(pe)
        else: attach(net, pe, d, stub=stub)

BUSOF = {}
for _n in ("CSI_D0_P", "CSI_D0_N", "CSI_D1_P", "CSI_D1_N", "CSI_CLK_P", "CSI_CLK_N"): BUSOF[_n] = "CSI"
for _n in ("CAM_I2C_SCL", "CAM_I2C_SDA", "CAM_MCLK", "CAM_RST_N"): BUSOF[_n] = "CAM"
for _n in ("USB_N", "USB_P"): BUSOF[_n] = "USB"
for _n in ("MIC_BIAS", "MIC0_P", "MIC0_N"): BUSOF[_n] = "MIC"
for _n in ("SDMMC_D0", "SDMMC_D1", "SDMMC_D2", "SDMMC_D3", "SDMMC_CMD", "SDMMC_CLK", "SDMMC_DET"): BUSOF[_n] = "SDMMC"
for _n in ("ETH_RX_N", "ETH_RX_P", "ETH_TX_N", "ETH_TX_P"): BUSOF[_n] = "ETH"

def box(x0, y0, x1, y1, title):
    ITEMS.append(f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0) (type default)) (fill (type none)) (uuid "{U()}"))')
    ITEMS.append(f'(text "{esc(title)}" (exclude_from_sim no) (at {round(x0 + 1.27, 2)} {round(y0 + 3.81, 2)} 0) '
                 f'(effects (font (size 2.54 2.54) (thickness 0.508) bold) (justify left)) (uuid "{U()}"))')

def bus_wire(a, b):
    ITEMS.append(f'(bus (pts (xy {round(a[0],4)} {round(a[1],4)}) (xy {round(b[0],4)} {round(b[1],4)})) '
                 f'(stroke (width 0) (type default)) (uuid "{U()}"))')

def bus_entry(x, y):
    ITEMS.append(f'(bus_entry (at {round(x,4)} {round(y,4)}) (size 2.54 2.54) (stroke (width 0) (type default)) (uuid "{U()}"))')

def bus_label(name, pt):
    ITEMS.append(f'(global_label "{{{name}}}" (shape bidirectional) (at {round(pt[0],4)} {round(pt[1],4)} 0) (fields_autoplaced yes) '
                 f'(effects (font (size 1.27 1.27)) (justify left)) (uuid "{U()}") '
                 f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {round(pt[0],4)} {round(pt[1],4)} 0) (hide yes) (show_name no) '
                 f'(do_not_autoplace no) (effects (font (size 1.27 1.27)) (justify left))))')

def place_unit(u, x, y, bus_gap=27.94):
    lib = "P_RV1106G3:RV1106G3"
    inst(lib, "SOC_U301", "RV1106G3", x, y, 0, unit=u, ref_pos=(x, y - 3.0), val_pos=(x, y - 1.2), just_ref="left", just_val="left",
         fp="P_RV1106G3:QFN-128-1EP_12.3x12.3mm_P0.35mm", pins=[g[0] for g in RV_GEO[u]],
         extra=[("LCSC Part #", "C5328706"), ("MPN", "RV1106G3")])
    if u == 1: bom("SOC_U301", "RV1106G3", "C5328706", "RV1106G3")
    L, R = ALLU[u]
    for p in L:
        pe, d = pin_end(lib, u, p, x, y, 0)
        name, net, kind = SUPPLY[p]
        attach(net, pe, d, stub=2 * G, scope="G" if net in RAILS else "L")
    groups = {}
    for p in R:
        pe, d = pin_end(lib, u, p, x, y, 0)
        if p in USED:
            net, fn, sc = USED[p]
            bus = BUSOF.get(net)
            if bus:
                xb = round(pe[0] + bus_gap, 4)
                wire(pe, (xb - G, pe[1]))
                label(net, (round(pe[0] + G, 4), pe[1]), (1, 0), "L")
                bus_entry(xb - G, pe[1])
                groups.setdefault(bus, []).append(pe[1])
                groups[bus + "_x"] = xb
            else:
                attach(net, pe, d, stub=2 * G, scope=sc)
        elif p in ANALOG:
            attach(ANALOG[p][1], pe, d, stub=2 * G, scope="L")
        else:
            noconnect(pe)
    for k, v in list(groups.items()):
        if k.endswith("_x"): continue
        xb = groups[k + "_x"]
        y1, y2 = min(v) + G, max(v) + G
        bus_wire((xb, y1), (xb, y2))
        bus_label(k, (xb, y2))

def main():
    t = open(SRC_ORIG).read()
    top = split_top(t)
    keep = []
    lib_a = lib_b = None
    for a, b in top:
        s = t[a:b]
        kind = s[1:].split()[0]
        if kind == "lib_symbols":
            lib_a, lib_b = a, b; continue
        if kind in ("version", "generator", "generator_version", "uuid", "paper", "title_block"):
            continue
        if kind == "symbol":
            m = re.search(r'\(at ([-\d.]+) ([-\d.]+)', s); xs = [float(m[1])]
        else:
            xs = [float(v) for v in re.findall(r'\((?:at|xy|start|end) ([-\d.]+) [-\d.]+', s)]
        if xs and min(xs) <= 303.6 and kind in ("wire", "bus", "bus_entry", "junction", "no_connect", "label", "global_label",
                                                  "rectangle", "text", "symbol"):
            continue
        keep.append(s)
    header = t[:lib_a].replace('(paper "A3")', '(paper "A2")')
    libsec = t[lib_a:lib_b]
    subs = split_top(libsec)
    lib_kept = [libsec[a:b] for a, b in subs if not libsec[a:a + 40].startswith('(symbol "P_Core1106:Core1106"')]
    existing = set(re.match(r'\(symbol "([^"]+)"', s)[1] for s in lib_kept)
    for lid, txt in LIBS.items():
        if lid not in existing: lib_kept.append(txt)

    # =============================================================== SoC (left column)
    box(30.48, 33.02, 152.4, 136.0, "SoC - power, analog, USB, codec, Ethernet PHY (U301A)")
    place_unit(1, 70.0, 48.0)
    box(30.48, 141.0, 152.4, 216.0, "SoC - camera interface MIPI CSI (U301D)")
    place_unit(4, 70.0, 156.0)
    box(30.48, 221.0, 152.4, 296.0, "SoC - microSD and boot flash interface (U301E)")
    place_unit(5, 70.0, 236.0)
    box(30.48, 301.0, 152.4, 372.0, "Boot flash (SPI NAND)")
    ic("P_W25N01GVZEIG:W25N01GVZEIG", "NAND_U304", "W25N01GVZEIG", 72.0, 320.0,
       {"1": "FSPI_CS0", "6": "FSPI_CLK", "5": "FSPI_D0", "2": "FSPI_D1", "3": "FSPI_D2", "7": "FSPI_D3", "8": "VCC_3V3", "4": "GND"},
       fp="Package_SON:WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm", stub=2 * G, lcsc=("C907680", "W25N01GVZEIG"))
    part("R", "22R", 110.0, 328.0, "FSPI_CLK_SOC", "FSPI_CLK")
    part("R", "10K", 124.0, 328.0, "VCC_3V3", "FSPI_CS0")
    bank(138.0, 330.0, "VCC_3V3", ["100nF"], title="NAND VCC")

    # =============================================================== clocks / RTC / straps (middle column)
    box(156.21, 33.02, 303.53, 86.0, "24 MHz oscillator")
    part("R", "1M", 176.0, 64.0, "XOUT24", "XIN24")
    part("R", "22R", 192.0, 64.0, "XOUT24", "XTAL_X2")
    part("C", "18pF", 208.0, 64.0, "XTAL_X2", "GND")
    inst("Device:Crystal_GND24", "XTAL_Y301", "24MHz", 238.0, 64.0, 0, fp="Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm",
         ref_pos=(238.0, 52.0), val_pos=(238.0, 77.0), just_ref="", just_val="",
         extra=[("Description", "24 MHz passive crystal 2016, 18pF load (Luckfox Core1106 reference)"), ("LCSC Part #", "C648936"), ("MPN", "7D024000Q01")])
    bom("XTAL_Y301", "24MHz", "C648936", "7D024000Q01")
    for num, net in (("1", "XIN24"), ("3", "XTAL_X2"), ("2", "GND"), ("4", "GND")):
        pe, d = pin_end("Device:Crystal_GND24", 1, num, 238.0, 64.0, 0); attach(net, pe, d, stub=2 * G)
    part("C", "18pF", 272.0, 64.0, "XIN24", "GND")

    box(156.21, 90.0, 303.53, 138.0, "RTC (not used: 32.768 kHz crystal DNP) and RTC supply")
    inst("Device:Crystal", "RTC_Y302", "32.768kHz", 190.0, 108.0, 0, fp="Crystal:Crystal_SMD_2012-2Pin_2.0x1.2mm",
         ref_pos=(190.0, 100.0), val_pos=(190.0, 116.0), just_ref="", just_val="",
         extra=[("Description", "DNP: RTC not used. 32.768 kHz crystal 2012, 12.5pF load (fit with its two 18pF caps if an RTC is ever needed)"), ("LCSC Part #", "C97607"), ("MPN", "SC-20S 32.768kHz 12.5pF")], dnp=True)
    for num, net in (("1", "XIN32K"), ("2", "XOUT32K")):
        pe, d = pin_end("Device:Crystal", 1, num, 190.0, 108.0, 0); attach(net, pe, d, stub=2 * G)
    part("C", "18pF", 172.0, 124.0, "XIN32K", "GND", dnp=True)
    part("C", "18pF", 208.0, 124.0, "XOUT32K", "GND", dnp=True)
    part("R", "100R", 232.0, 114.0, "VCC_3V3_RTC", "RTC_AVDD3V3")
    part("C", "1uF", 246.0, 114.0, "RTC_AVDD3V3", "GND")
    inst("Device:D_Schottky", nref("D"), "RB521S-30", 272.0, 106.0, 0, fp="Diode_SMD:D_SOD-523", ref_pos=(272.0, 100.0), val_pos=(272.0, 112.0),
         just_ref="", just_val="", extra=[("Description", "Backup-supply OR: VCC_3V3 -> VCC_3V3_RTC"), ("LCSC Part #", "C8523"), ("MPN", "RB521S-30")])
    bom("D301", "RB521S-30", "C8523", "RB521S-30")
    pe, d = pin_end("Device:D_Schottky", 1, "2", 272.0, 106.0, 0); attach("VCC_3V3", pe, d, stub=G)
    pe, d = pin_end("Device:D_Schottky", 1, "1", 272.0, 106.0, 0); attach("VCC_3V3_RTC", pe, d, stub=G)
    flag("VCC_3V3_RTC", 288.0, 126.0)
    flag("RTC_AVDD3V3", 266.0, 128.0)

    box(156.21, 142.0, 303.53, 176.0, "Reference / strap resistors and codec bias")
    part("R", "240R 1%", 176.0, 162.0, "DRAM_ZQ", "GND")
    part("R", "6.04K 1%", 200.0, 162.0, "ETH_EXTR", "GND")
    part("C", "4.7uF", 224.0, 162.0, "CODEC_VCM", "GND")
    part("R", "0R", 248.0, 162.0, "AGND_CODEC", "GND")
    flag("AGND_CODEC", 268.0, 168.0)

    box(156.21, 181.0, 303.53, 240.0, "SoC - PMU GPIO0 / UART0 / JTAG (U301B)")
    place_unit(2, 176.0, 192.0)
    box(156.21, 245.0, 303.53, 322.0, "SoC - status LEDs, charger and power GPIO (U301C)")
    place_unit(3, 176.0, 256.0)

    box(156.21, 327.0, 303.53, 400.0, "Filtered analog supplies")
    filt(176.0, 350.0, True, "VCC_1V8", "AVDD1V8_OSC", ["100nF", "100nF"], "OSC / PLL / OTP / ETH 1V8")
    filt(226.0, 350.0, True, "VCC_3V3", "AVDD3V3_ETH", ["100nF"], "ETH PHY 3V3")
    filt(270.0, 350.0, False, "VCC_1V8", "AVDD1V8_USB", ["100nF"], "USB / SARADC 1V8")
    filt(176.0, 382.0, False, "VCC_1V8", "MIPI_AVDD1V8", ["100nF"], "MIPI CSI 1V8")
    filt(226.0, 382.0, True, "VCC_1V8", "VCC1V8_CODEC", ["10uF", "100nF"], "CODEC 1V8")

    # =============================================================== power (right region)
    box(396.24, 33.02, 575.0, 112.0, "5V to 3V3 / 0V9 / 1V8 triple buck (EA3036C, per Luckfox Core1106)")
    ic("P_EA3036C:EA3036C", "BUCK_U302", "EA3036C", 440.0, 52.0,
       {"10": "VCC_5V0", "7": "VCC_5V0", "19": "VCC_5V0", "16": "VCC_5V0", "9": "EN_3V3", "8": "EN_0V9", "18": "EN_1V8",
        "11": "LX_3V3", "14": "FB_3V3", "6": "LX_0V9", "3": "FB_0V9", "20": "LX_1V8", "2": "FB_1V8",
        "12": "GND", "13": "GND", "4": "GND", "5": "GND", "1": "GND", "17": "GND", "15": "GND", "21": "GND"},
       fp="Package_DFN_QFN:QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm", stub=2 * G, lcsc=("C570857", "EA3036CQBR"))
    bank(520.0, 74.0, "VCC_5V0", ["10uF", "10uF", "10uF", "10uF"], title="VIN decoupling")

    box(396.24, 116.0, 575.0, 154.0, "Enable sequencing (RC delay as Luckfox: 0V9, then 1V8, then 3V3)")
    for k, (net, rv, cv) in enumerate((("EN_0V9", "10K", None), ("EN_1V8", "100K", "100nF"), ("EN_3V3", "200K", "100nF"))):
        x = 420.0 + 50.0 * k
        part("R", rv, x, 140.0, "VCC_5V0", net)
        if cv: part("C", cv, x + 14.0, 140.0, net, "GND")

    def channel(bx0, lx, out, fb, rtop, rbot, cff, caps, title):
        box(bx0, 158.0, bx0 + 59.0, 234.0, title)
        y1, y2 = 186.0, 218.0
        part("L", "1uH", bx0 + 10.0, y1, lx, out)
        part("R", rtop, bx0 + 24.0, y1, out, fb)
        part("R", rbot, bx0 + 38.0, y1, fb, "GND")
        part("C", cff, bx0 + 52.0, y1, out, fb)
        bank(bx0 + 10.0, y2, out, caps)
        flag(out, bx0 + 38.0, y2 + 2.0)
    channel(396.24, "LX_3V3", "VCC_3V3", "FB_3V3", "40.2K 1%", "9.1K 1%", "220pF", ["4.7uF", "4.7uF"], "3V3 channel (FB 0.6V)")
    channel(458.74, "LX_0V9", "VDD_0V9", "FB_0V9", "47K 1%", "100K 1%", "220pF", ["10uF", "10uF"], "0V9 channel")
    channel(521.24, "LX_1V8", "VCC_1V8", "FB_1V8", "200K 1%", "100K 1%", "220pF", ["4.7uF", "10uF"], "1V8 channel")

    box(396.24, 238.0, 575.0, 304.0, "DDR rail buck (TLV62569DBVR, 2A) to VCC_DDR 1.36V")
    ic("P_TLV62569DBVR:TLV62569DBVR", "DDR_U303", "TLV62569DBVR", 424.0, 258.0,
       {"4": "VCC_5V0", "1": "EN_DDR", "3": "LX_DDR", "5": "FB_DDR", "2": "GND"},
       fp="Package_TO_SOT_SMD:SOT-23-5", stub=2 * G, lcsc=("C141836", "TLV62569DBVR"))
    part("L", "1uH", 478.0, 262.0, "LX_DDR", "VCC_DDR")
    part("R", "127K 1%", 494.0, 262.0, "VCC_DDR", "FB_DDR")
    part("R", "100K 1%", 510.0, 262.0, "FB_DDR", "GND")
    part("C", "6.8pF", 526.0, 262.0, "VCC_DDR", "FB_DDR")
    part("R", "100K", 478.0, 288.0, "VCC_5V0", "EN_DDR")
    bank(500.0, 288.0, "VCC_DDR", ["22uF", "100nF"], title="VCC_DDR output (1uH + 22uF per TI table)")
    bank(430.0, 288.0, "VCC_5V0", ["10uF", "100nF"], title="VIN decoupling")
    flag("VCC_DDR", 548.0, 292.0)

    box(396.24, 308.0, 575.0, 412.0, "RV1106G3 decoupling (Luckfox Core1106 values) - place close to the pins")
    bank(410.0, 334.0, "VDD_0V9", ["10uF", "10uF", "1uF", "1uF", "100nF", "100nF", "100nF", "100nF"], title="VDD_0V9 (DVDD1-7, PLL, PMU)")
    bank(410.0, 366.0, "VDD_ARM", ["10uF", "1uF", "100nF"], title="VDD_ARM (CPU_DVDD)")
    part("R", "0R", 452.0, 362.0, "VDD_0V9", "VDD_ARM", extra=[("Description", "Bridges VDD_0V9 to CPU_DVDD (Luckfox R10). Remove to feed CPU rail separately")])
    flag("VDD_ARM", 440.0, 372.0)
    bank(466.0, 366.0, "VCC_DDR", ["10uF", "10uF", "1uF", "100nF"], title="VCC_DDR (DDR_VDDQ1-3)")
    bank(410.0, 396.0, "VCC_1V8", ["1uF", "100nF"], title="VCC_1V8 (DDR_PLL_AVDD1V8)")
    bank(466.0, 396.0, "VCC_3V3", ["100nF"] * 7, title="VCC_3V3 (VCCIO1/3/4/5/6, PMU, USB)")

    # added late on purpose: keeps every earlier reference/UUID stable for the PCB work in progress
    part("C", "10uF", 146.0, 358.0, "VCC_3V3", "GND")           # NAND bulk cap (Luckfox: 10uF + 100nF)
    part("R", "10K", 100.0, 358.0, "VCC_3V3", "FSPI_D2")      # /WP pull-up (Luckfox Pico Pro/Max: 10K on IO2 and IO3)
    part("R", "10K", 114.0, 358.0, "VCC_3V3", "FSPI_D3")      # /HOLD pull-up
    jumper_dnp("MASKROM_JP301", 130.0, 358.0, "FSPI_CLK", "GND",
               "DO NOT POPULATE. Bridge (0R or solder blob) to short flash CLK to GND at power-up to force RV1106 MaskROM/USB download if the flash is corrupted. Remove after flashing.")


    return header, lib_kept, keep

def assemble():
    header, lib_kept, keep = main()
    return header + "(lib_symbols\n" + "\n".join(lib_kept) + "\n)\n" + "\n".join(keep) + "\n" + "\n".join(ITEMS) + "\n)\n"

# ------------------------------------------------------------------ libraries + footprint + tables
def qfn_footprint():
    pitch, per, hb, plen, pw = 0.35, 32, 6.15, 0.85, 0.20
    cen = hb - 0.125           # pad centre distance from origin
    span = (per - 1) * pitch / 2
    pads = []
    def pad(num, x, y, w, h):
        pads.append(f'\t(pad "{num}" smd roundrect (at {x:.4f} {y:.4f}) (size {w} {h}) (layers "F.Cu" "F.Mask" "F.Paste") '
                    f'(roundrect_rratio 0.25) (uuid "{U()}"))')
    for i in range(per):
        pad(1 + i, -cen, -span + i * pitch, plen, pw)           # left, top->bottom
        pad(33 + i, -span + i * pitch, cen, pw, plen)           # bottom, left->right
        pad(65 + i, cen, span - i * pitch, plen, pw)            # right, bottom->top
        pad(97 + i, span - i * pitch, -cen, pw, plen)           # top, right->left
    pads.append(f'\t(pad "129" smd rect (at 0 0) (size 6.8 6.8) (layers "F.Cu" "F.Mask") (uuid "{U()}"))')
    for gx in (-2.3, 0, 2.3):
        for gy in (-2.3, 0, 2.3):
            pads.append(f'\t(pad "" smd rect (at {gx} {gy}) (size 1.9 1.9) (layers "F.Paste") (uuid "{U()}"))')
    def ln(x1, y1, x2, y2, layer, w):
        return (f'\t(fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{U()}"))')
    b = 6.15
    g = [ln(-b, -b + 1, -b + 1, -b, "F.Fab", 0.1), ln(-b + 1, -b, b, -b, "F.Fab", 0.1), ln(b, -b, b, b, "F.Fab", 0.1),
         ln(b, b, -b, b, "F.Fab", 0.1), ln(-b, b, -b, -b + 1, "F.Fab", 0.1)]
    c = 6.8
    g += [ln(-c, -c, c, -c, "F.CrtYd", 0.05), ln(c, -c, c, c, "F.CrtYd", 0.05), ln(c, c, -c, c, "F.CrtYd", 0.05), ln(-c, c, -c, -c, "F.CrtYd", 0.05)]
    s = 6.3   # silk corner marks (clear of pads)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        if (sx, sy) == (-1, -1):
            g.append(ln(-s, -s + 1.2, -s, -s, "F.SilkS", 0.12)); g.append(ln(-s, -s, -s + 1.2, -s, "F.SilkS", 0.12))
        else:
            g.append(ln(sx * s, sy * (s - 1.2), sx * s, sy * s, "F.SilkS", 0.12)); g.append(ln(sx * s, sy * s, sx * (s - 1.2), sy * s, "F.SilkS", 0.12))
    g.append(f'\t(fp_circle (center {-s - 0.6} {-span}) (end {-s - 0.4} {-span}) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{U()}"))')
    def fprop(n, v, x, y, layer, hide=False):
        return (f'\t(property "{n}" "{v}" (at {x} {y} 0) (layer "{layer}") {"(hide yes) " if hide else ""}(uuid "{U()}") '
                f'(effects (font (size 1 1) (thickness 0.15))))')
    name = "QFN-128-1EP_12.3x12.3mm_P0.35mm"
    return name, ("(footprint \"%s\"\n\t(version 20240108)\n\t(generator \"pcbnew\")\n\t(generator_version \"8.0\")\n\t(layer \"F.Cu\")\n" % name
        + "\t(descr \"Rockchip RV1106G2/G3 QFN128 12.3x12.3mm P0.35mm, EP 7.0x7.0 (datasheet Rev 2.2, Fig 2-5/2-7). Pad geometry derived from package drawing - VERIFY against fab/assembly rules\")\n"
        + "\t(tags \"QFN RV1106 RK\")\n"
        + fprop("Reference", "REF**", 0, -7.9, "F.SilkS") + "\n" + fprop("Value", name, 0, 7.9, "F.Fab") + "\n"
        + fprop("Footprint", "", 0, 0, "F.Fab", True) + "\n" + fprop("Datasheet", "", 0, 0, "F.Fab", True) + "\n"
        + "\t(attr smd)\n" + "\n".join(g) + "\n" + "\n".join(pads) + "\n)\n")

def sym_lib_file(inner):
    return ('(kicad_symbol_lib (version 20251024) (generator "pelican_build") (generator_version "10.0")\n' + inner + "\n)\n")

def install():
    """write schematic, libraries and lib tables into avionics-pelican-hw-2"""
    open(OUT, "w").write(assemble())
    libs = {"P_RV1106G3": RV_TXT, "P_EA3036C": BUCK_TXT, "P_TLV62569DBVR": DDR_TXT, "P_W25N01GVZEIG": NAND_TXT}
    for ln, txt in libs.items():
        d = f"{HW2}/libraries/{ln}"
        os.makedirs(d, exist_ok=True)
        open(f"{d}/{ln}.kicad_sym", "w").write(sym_lib_file(txt))
    fpn, fptxt = qfn_footprint()
    os.makedirs(f"{HW2}/libraries/P_RV1106G3/footprints.pretty", exist_ok=True)
    open(f"{HW2}/libraries/P_RV1106G3/footprints.pretty/{fpn}.kicad_mod", "w").write(fptxt)
    # tables (idempotent)
    st = open(f"{HW2}/sym-lib-table").read()
    for ln in libs:
        if f'(name "{ln}")' not in st:
            ent = f'\t(lib (name "{ln}") (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{ln}/{ln}.kicad_sym") (options "") (descr ""))\n'
            st = st.rstrip()[:-1].rstrip() + "\n" + ent + ")\n"
    st = re.sub(r'\t\(lib \(name "P_MP1605GTF-Z"\)[^\n]*\n', "", st)
    open(f"{HW2}/sym-lib-table", "w").write(st)
    import shutil
    shutil.rmtree(f"{HW2}/libraries/P_MP1605GTF-Z", ignore_errors=True)
    # BOM (LCSC) for the new Core page
    with open(f"{HW2}/scripts/rv1106_core_gen/lcsc_picks.csv", "w") as f:
        f.write("LCSC,MPN,Value,Qty,Refs\n")
        for l, (mpn, refs, val) in sorted(BOM.items(), key=lambda kv: kv[1][1][0]):
            f.write(f'{l},{mpn},{val},{len(refs)},"{" ".join(refs)}"\n')
    ft = open(f"{HW2}/fp-lib-table").read()
    if '(name "P_RV1106G3")' not in ft:
        ent = '\t(lib (name "P_RV1106G3") (type "KiCad") (uri "${KIPRJMOD}/libraries/P_RV1106G3/footprints.pretty") (options "") (descr ""))\n'
        ft = ft.rstrip()[:-1].rstrip() + "\n" + ent + ")\n"
    open(f"{HW2}/fp-lib-table", "w").write(ft)
    print("installed into", HW2)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--install":
        install()
    else:
        out = assemble()
        dest = sys.argv[1] if len(sys.argv) > 1 else "/tmp/core_test.kicad_sch"
        open(dest, "w").write(out)
        print("wrote", dest, len(out), "bytes;", len(ITEMS), "items")
