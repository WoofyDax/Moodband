"""Check that the generated Gerber/Excellon files parse and have the expected geometry."""
import pathlib, warnings
warnings.simplefilter("ignore")
from gerbonara import GerberFile
G = pathlib.Path(__file__).parent / "gerbers"
o = GerberFile.open(G / "moodband.gko"); (x0, y0), (x1, y1) = o.bounding_box()
assert abs((x1 - x0) - 36.1) < .1 and abs((y1 - y0) - 36.1) < .1, "outline must be a 36 mm circle"
for ext in ("gtl", "gbl", "gts", "gbs", "gto"): assert len(GerberFile.open(G / f"moodband.{ext}").objects) > 0, ext
assert (G / "moodband-PTH.drl").read_text().count("X") >= 3 and (G / "moodband-NPTH.drl").read_text().count("X") == 3
print("pcb gerbers OK: 36 mm outline, 5 layers, 3 mounting holes")
