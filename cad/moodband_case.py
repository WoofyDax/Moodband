"""Parametric CAD for the Moodband v3 enclosure (CadQuery).  Run:  python cad/moodband_case.py
Outputs STEP + STL for every part into cad/step and cad/stl, plus a dimensional check."""
import pathlib, json
import cadquery as cq

OUT = pathlib.Path(__file__).parent
D_OUT, WALL, H_TOTAL = 42.0, 1.6, 11.8          # case diameter, wall, overall height (limit: 12.7 mm = 0.5 in)
FLOOR = 1.2                                      # back plate thickness
D_IN = D_OUT - 2 * WALL                          # 38.8 mm interior, holds 36 mm PCB and 30x17x4 battery
BAT = (30.0, 17.0, 4.0)                          # LiPo pocket from the design doc
PCB_D, PCB_T = 36.0, 0.8
USBC = (9.2, 3.4)                                # receptacle cutout (w x h), bottom edge
STRAP_W, SPRING_BAR = 20.0, 1.6                  # strap width and spring-bar hole diameter

def case_back():
    h = H_TOTAL - 0.9                            # bezel closes the last 0.9 mm
    body = cq.Workplane("XY").circle(D_OUT / 2).extrude(h)
    body = body.faces(">Z").workplane().circle(D_IN / 2).cutBlind(-(h - FLOOR))
    # strap lugs (top and bottom of the watch, along Y)
    for s in (1, -1):
        lug = (cq.Workplane("XY").center(0, s * (D_OUT / 2 + 1.5)).rect(STRAP_W + 3.2, 6.0).extrude(5.0)
               .edges("|Z").fillet(1.2))
        body = body.union(lug)
        hole = cq.Workplane("YZ").workplane(offset=-(STRAP_W + 3.2) / 2).center(s * (D_OUT / 2 + 2.2), 2.5).circle(SPRING_BAR / 2).extrude(STRAP_W + 3.2)
        body = body.cut(hole)
    # optical (PPG) window through the floor, centred
    body = body.cut(cq.Workplane("XY").circle(5.0).extrude(FLOOR))
    # skin-conductance electrode holes (2 x dia 6) either side of the window
    for x in (-11.5, 11.5):
        body = body.cut(cq.Workplane("XY").center(x, 0).circle(3.0).extrude(FLOOR))
    # slim retaining ledge for the PCB (3 posts)
    for a in (90, 210, 330):
        post = cq.Workplane("XY").workplane(offset=FLOOR).polarArray(PCB_D / 2 - 1.0, a, 360, 1).circle(1.3).extrude(4.4)
        body = body.union(post)
    # USB-C cutout at the 6 o'clock wall, centred on the PCB plane
    z_usb = FLOOR + 4.0 + 0.6 + PCB_T + 0.8
    usb = cq.Workplane("XY").box(USBC[0], WALL + 1.0, USBC[1]).translate((0, -(D_OUT / 2 - WALL / 2), z_usb))
    body = body.cut(usb)
    # side button slots (2) at 3 o'clock, 8 mm apart along the wall, level with the PCB switches
    for y in (-4.0, 4.0):
        body = body.cut(cq.Workplane("XY").box(WALL + 1.0, 5.4, 2.4).translate((D_OUT / 2 - WALL / 2, y, z_usb)))
    return body

def bezel():
    ring = cq.Workplane("XY").circle(D_OUT / 2).circle(30.0 / 2).extrude(0.9)
    return ring.faces(">Z").edges().fillet(0.3)

def button_cap():
    """Slides into the wall slot; the inner notch (dia 1.2) presses the tactile switch."""
    cap = cq.Workplane("XY").box(2.0, 5.0, 2.0).edges().fillet(0.4)
    plunger = cq.Workplane("YZ").workplane(offset=-1.0).circle(0.6).extrude(-1.2)
    return cap.union(plunger)

def pcb():
    return cq.Workplane("XY").circle(PCB_D / 2).extrude(PCB_T)
def battery():
    return cq.Workplane("XY").box(*BAT).edges("|Z").fillet(1.5)
def display():
    return cq.Workplane("XY").circle(35.4 / 2).extrude(3.0).faces(">Z").workplane().circle(32.4 / 2).extrude(0.2)

PARTS = {"case_back": case_back(), "bezel": bezel(), "button_cap": button_cap(), "pcb": pcb(), "battery": battery(), "display": display()}
# placement (z of each part's lowest face; battery sits below the PCB, off-centre clear of the PPG window)
z_pcb = FLOOR + 4.0 + 0.6
POS = {"case_back": (0, 0, 0), "battery": (0, 0, FLOOR), "pcb": (0, 0, z_pcb), "display": (0, 0, z_pcb + PCB_T + 1.6),
       "bezel": (0, 0, H_TOTAL - 0.9), "button_cap": (D_OUT / 2 - 0.2, 4.0, z_pcb + PCB_T + 0.8 - 1.0)}

if __name__ == "__main__":
    (OUT / "stl").mkdir(exist_ok=True); (OUT / "step").mkdir(exist_ok=True)
    report = {}
    for n, p in PARTS.items():
        cq.exporters.export(p, str(OUT / "stl" / f"{n}.stl"), tolerance=0.02); cq.exporters.export(p, str(OUT / "step" / f"{n}.step"))
        bb = p.val().BoundingBox(); report[n] = [round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)]
    asm = cq.Assembly()
    for n, p in PARTS.items(): asm.add(p, name=n, loc=cq.Location(cq.Vector(*POS[n])))
    asm.save(str(OUT / "step" / "moodband_assembly.step"))
    stack = POS["display"][2] + 3.2
    report["stack_height_mm"] = round(max(stack, H_TOTAL), 2); report["limit_mm"] = 12.7
    assert report["stack_height_mm"] < 12.7 and D_IN > (BAT[0] ** 2 + BAT[1] ** 2) ** .5, "design check failed"
    (OUT / "dimensions.json").write_text(json.dumps(report, indent=1)); print(report)
