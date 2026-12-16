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
PINS = json.load(open(os.path.join(os.path.dirname(__file__), "../dl/rv1106g3_pins.json")))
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

