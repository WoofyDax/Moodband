"""Generate the MOCK Moodband v3 circuit board as Gerber + Excellon, plus BOM / netlist / pick-and-place.
Round 36 mm board, 4-layer concept shown as 2 copper layers. Run:  python pcb/generate.py
MOCK: placement and routing illustrate the design; it has not been through a DRC or a fab review."""
import math, csv, pathlib, zipfile
OUT = pathlib.Path(__file__).parent; G = OUT / "gerbers"; G.mkdir(exist_ok=True)
R_BOARD = 18.0
class Layer:
    def __init__(s, name): s.name, s.ap, s.cmds = name, {}, []
    def _ap(s, kind, w, h=None):
        key = (kind, w, h)
        if key not in s.ap: s.ap[key] = 10 + len(s.ap)
        return s.ap[key]
    def flash(s, x, y, kind, w, h=None): s.cmds.append((s._ap(kind, w, h), "flash", x, y))
    def line(s, pts, w):
        a = s._ap("C", w)
        s.cmds.append((a, "line", pts))
    def text(s):
        f = lambda v: int(round(v * 1e6))
        o = ["G04 Moodband mock*", "%FSLAX46Y46*%", "%MOMM*%", f"G04 {s.name}*"]
        for (k, w, h), n in s.ap.items():
            o.append(f"%ADD{n}{'C,%.4f' % w if k == 'C' else '%s,%.4f' % (k, w) + 'X%.4f' % h}*%")
        o.append("G01*")
        for a, kind, *r in s.cmds:
            o.append(f"D{a}*")
            if kind == "flash": o.append(f"X{f(r[0])}Y{f(r[1])}D03*")
            else:
                (x, y), rest = r[0][0], r[0][1:]; o.append(f"X{f(x)}Y{f(y)}D02*")
                o += [f"X{f(px)}Y{f(py)}D01*" for px, py in rest]
        return "\n".join(o + ["M02*"])
L = {n: Layer(n) for n in ("GTL", "GBL", "GTS", "GBS", "GTO", "GKO")}
parts = []   # (ref, value, footprint, x, y, side, mpn)
def pad(side, x, y, kind, w, h=None):
    L["GTL" if side == "T" else "GBL"].flash(x, y, kind, w, h); L["GTS" if side == "T" else "GBS"].flash(x, y, kind, w + .1, (h or w) + .1 if kind != "C" else None)
def silk_box(x, y, w, h):
    L["GTO"].line([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2), (x - w / 2, y - h / 2)], .12)
drills = []   # (x, y, dia, plated)
# outline
L["GKO"].line([(R_BOARD * math.cos(math.radians(a)), R_BOARD * math.sin(math.radians(a))) for a in range(0, 361, 5)], .1)
# mounting holes at 90/210/330 deg, radius 17 (match the case posts)
for a in (90, 210, 330): drills.append((17 * math.cos(math.radians(a)), 17 * math.sin(math.radians(a)), 1.5, False))
P = {}  # pad registry: name -> (x, y, side)
def add(ref, name, x, y, side="T", kind="R", w=.3, h=.3):
    pad(side, x, y, kind, w, h); P[f"{ref}.{name}"] = (x, y, side)
# U1 MCU: 8x8 ball grid, 0.9 mm pitch, at (-4, 4)  (reference part NXP MCX N947, package to confirm)
for i in range(8):
    for j in range(8): add("U1", f"{'ABCDEFGH'[i]}{j+1}", -4 + (i - 3.5) * .9, 4 + (j - 3.5) * .9, "T", "C", .4)
silk_box(-4, 4, 7.6, 7.6); parts.append(("U1", "MCX N947 (NPU MCU)", "BGA-64 (mock)", -4, 4, "T", "NXP MCXN947"))
# U2 ESP32-C3 module castellations at (10, 2)
for k in range(8): add("U2", f"L{k+1}", 6.2, 2 + (k - 3.5) * 1.0, "T", "R", 1.2, .6); add("U2", f"R{k+1}", 13.8, 2 + (k - 3.5) * 1.0, "T", "R", 1.2, .6)
silk_box(10, 2, 8, 9); parts.append(("U2", "ESP32-C3 module (BLE/Wi-Fi)", "module-16 (mock)", 10, 2, "T", "Espressif ESP32-C3-MINI-1"))
# U3 PPG sensor on the skin side, centred
for k in range(7): add("U3", f"T{k+1}", -2.4 + k * .8, 1.2, "B", "R", .5, .8); add("U3", f"B{k+1}", -2.4 + k * .8, -1.2, "B", "R", .5, .8)
parts.append(("U3", "MAX30102 PPG / SpO2", "OLGA-14", 0, 0, "B", "Analog Devices MAX30102"))
# U4 charger, SOT-23-5
for k, (dx, dy) in enumerate([(-.95, -1.1), (0, -1.1), (.95, -1.1), (.95, 1.1), (-.95, 1.1)]): add("U4", str(k + 1), -10 + dx, -5 + dy, "T", "R", .6, 1.1)
parts.append(("U4", "MCP73831 LiPo charger", "SOT-23-5", -10, -5, "T", "Microchip MCP73831T-2ACI/OT"))
# U5 skin-temperature sensor next to the optical window
for k in range(3): add("U5", str(k + 1), 6 + k * .65, -7, "B", "R", .35, .5)
parts.append(("U5", "TMP117 skin temperature", "WSON-6 (mock)", 6.65, -7, "B", "TI TMP117AIDRVR"))
# J1 USB-C at 6 o'clock
for k in range(12): add("J1", str(k + 1), -2.75 + k * .5, -14.2, "T", "R", .3, 1.1)
for sx in (-4.3, 4.3): add("J1", "SH" + ("L" if sx < 0 else "R"), sx, -14.9, "T", "O", .9, 1.8)
silk_box(0, -15.2, 9.2, 3.2); parts.append(("J1", "USB-C receptacle", "USB-C-12P (mock)", 0, -14.8, "T", "GCT USB4125 or similar"))
# J2 display FPC 12 pins at (0, 12.5)
for k in range(12): add("J2", str(k + 1), -2.75 + k * .5, 12.5, "T", "R", .3, 1.2)
parts.append(("J2", "Display FPC (GC9A01 + CST816S)", "FPC-12P-0.5", 0, 12.8, "T", "1.28in round touch LCD"))
# buttons at 3 o'clock, y = +/-4 (aligned with the case slots)
for ref, y in (("SW1", -4), ("SW2", 4)):
    add(ref, "1", 14.6, y - 1.6, "T", "R", 1.0, .8); add(ref, "2", 14.6, y + 1.6, "T", "R", 1.0, .8)
    parts.append((ref, "Tactile switch 3x2", "SW-3x2", 14.6, y, "T", "side button"))
# battery and haptic motor pads
add("BT1", "+", -13.5, 6, "T", "R", 1.6, 1.2); add("BT1", "-", -13.5, 9, "T", "R", 1.6, 1.2); parts.append(("BT1", "LiPo 30x17x4 pads", "2-pad", -13.5, 7.5, "T", "30x17x4 1S LiPo"))
add("M1", "+", -13, -11, "T", "R", 1.4, 1.0); add("M1", "-", -10.5, -11, "T", "R", 1.4, 1.0); parts.append(("M1", "Haptic motor", "2-pad", -11.7, -11, "T", "coin ERM/LRA"))
# skin-conductance electrodes on the skin side, joined to the top by vias
for ref, x in (("E1", -11.5), ("E2", 11.5)):
    pad("B", x, 0, "C", 6.0); P[f"{ref}.1"] = (x, 0, "B"); drills.append((x, 3.4, .3, True)); parts.append((ref, "Skin electrode (SS304 pad)", "dia 6 mm", x, 0, "B", "stainless contact"))
# decoupling capacitors around the MCU
for k in range(6): c = (-9 + k * 1.3, 8.8); add(f"C{k+1}", "1", c[0], c[1], "T", "R", .5, .5); add(f"C{k+1}", "2", c[0], c[1] + .8, "T", "R", .5, .5); parts.append((f"C{k+1}", "100 nF", "0402", c[0], c[1] + .4, "T", "GRM155"))
# --- routing (mock): top layer Manhattan traces ---
def route(layer, a, b, w=.2, via=False, mid=None):
    (x1, y1, _), (x2, y2, _) = P[a], P[b]; pts = [(x1, y1)] + ([mid] if mid else [(x2, y1)]) + [(x2, y2)]
    L[layer].line(pts, w)
nets = {"VBUS": ("J1.1", "U4.4"), "VBAT": ("U4.3", "BT1.+"), "GND": ("J1.12", "U4.2"), "SDA": ("U1.A1", "U5.1"), "SCL": ("U1.A2", "U5.2"),
        "I2S/UART": ("U1.H8", "U2.L1"), "LCD_SPI": ("U1.D8", "J2.6"), "BTN1": ("U1.H1", "SW1.1"), "BTN2": ("U1.H2", "SW2.1"), "GSR_L": ("U1.B1", "E1.1"), "GSR_R": ("U1.B2", "E2.1")}
for n, (a, b) in nets.items():
    side = "GTL" if P[a][2] == P[b][2] == "T" else "GBL"
    route(side, a, b, .35 if n in ("VBUS", "VBAT", "GND") else .2)
# via fence for I2C to the skin-side sensors
for x, y in ((-2.4, 3.2), (-1.6, 3.2), (4.0, -5.8)): drills.append((x, y, .3, True)); L["GTL"].flash(x, y, "C", .6); L["GBL"].flash(x, y, "C", .6)
L["GTO"].line([(-17, 0), (-16, 0)], .15)
for k, l in L.items(): (G / f"moodband.{k.lower()}").write_text(l.text())
plated = [d for d in drills if d[3]]; npth = [d for d in drills if not d[3]]
def drl(items, plated_):
    t = ["M48", "METRIC,TZ", f"; {'PTH' if plated_ else 'NPTH'}"]; dias = sorted({d[2] for d in items})
    t += [f"T{i+1}C{d:.3f}" for i, d in enumerate(dias)] + ["%", "G05", "G90"]
    for i, d in enumerate(dias): t += [f"T{i+1}"] + [f"X{x:.3f}Y{y:.3f}" for x, y, dd, _ in items if dd == d]
    return "\n".join(t + ["M30"])
(G / "moodband-PTH.drl").write_text(drl(plated, True)); (G / "moodband-NPTH.drl").write_text(drl(npth, False))
with zipfile.ZipFile(OUT / "moodband_gerbers.zip", "w") as z:
    for f in sorted(G.iterdir()): z.write(f, f.name)
bom = {}
for r, v, fp, x, y, s, m in parts: bom.setdefault((v, fp, m), []).append(r)
with open(OUT / "bom.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Qty", "Designators", "Value", "Footprint", "Part"]); [w.writerow([len(r), " ".join(r), *k]) for k, r in bom.items()]
with open(OUT / "pick_and_place.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Ref", "X_mm", "Y_mm", "Side", "Rotation"]); [w.writerow([r, f"{x:.2f}", f"{y:.2f}", "top" if s == "T" else "bottom", 0]) for r, v, fp, x, y, s, m in parts]
with open(OUT / "netlist.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Net", "From", "To"]); [w.writerow([n, a, b]) for n, (a, b) in nets.items()]
print(f"{len(parts)} parts, {len(P)} pads, {len(drills)} holes, {len(nets)} nets")

# ---- preview images (matplotlib) ----
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Ellipse
def preview(side, path):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=170); fig.patch.set_facecolor("#0d1117")
    ax.add_patch(Circle((0, 0), R_BOARD, fc="#14532d", ec="#e5e7eb", lw=1.2))
    inv = lambda l: {v: k for k, v in L[l].ap.items()}
    for lay in ("GTL" if side == "top" else "GBL",):
        names = inv(lay)
        for c in L[lay].cmds:
            kind, w, h = names[c[0]]
            if c[1] == "flash":
                x, y = c[2], c[3]
                if kind == "C": ax.add_patch(Circle((x, y), w / 2, fc="#fbbf24", ec="none"))
                elif kind == "R": ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="#fbbf24", ec="none"))
                else: ax.add_patch(Ellipse((x, y), w, h, fc="#fbbf24", ec="none"))
            else:
                xs, ys = zip(*c[2]); ax.plot(xs, ys, color="#f59e0b", lw=max(w * 7, .6), solid_capstyle="round")
    if side == "top":
        for c in L["GTO"].cmds:
            if c[1] == "line": xs, ys = zip(*c[2]); ax.plot(xs, ys, color="white", lw=.6)
    for x, y, d, p in drills: ax.add_patch(Circle((x, y), d / 2, fc="#0d1117", ec="#9ca3af", lw=.4))
    for r, v, fp, x, y, s, m in parts:
        if (s == "T") == (side == "top") and not r.startswith("C"): ax.text(x, y + (3.6 if r in ("U1",) else 0), r, color="white", fontsize=6, ha="center", va="center", weight="bold")
    ax.set_xlim(-19, 19); ax.set_ylim(-19, 19); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Moodband v3 mock PCB, {side} (36 mm)", color="white", fontsize=9)
    fig.savefig(path, facecolor="#0d1117", bbox_inches="tight"); plt.close(fig)
img = OUT.parent / "images"; img.mkdir(exist_ok=True)
preview("top", img / "pcb_top.png"); preview("bottom", img / "pcb_bottom.png")
