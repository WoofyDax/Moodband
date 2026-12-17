"""Render assembled and exploded views of the enclosure from the STL files (matplotlib, no GPU needed)."""
import pathlib, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = pathlib.Path(__file__).parent
POS = {"case_back": (0, 0, 0), "battery": (0, 0, 1.2), "pcb": (0, 0, 5.8), "display": (0, 0, 8.2), "bezel": (0, 0, 10.9), "button_cap": (20.8, 4.0, 7.4)}
COL = {"case_back": "#4b5563", "battery": "#2563eb", "pcb": "#16a34a", "display": "#111827", "bezel": "#9ca3af", "button_cap": "#f59e0b"}

def load(n):
    b = (ROOT / "stl" / f"{n}.stl").read_bytes()
    if b[:5] == b"solid" and b"facet" in b[:300]:  # ascii
        v = np.array([[float(x) for x in l.split()[1:]] for l in b.decode().splitlines() if "vertex" in l]); return v.reshape(-1, 3, 3)
    k = int.from_bytes(b[80:84], "little"); a = np.frombuffer(b[84:84 + 50 * k], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].astype(float)

def draw(name, explode, elev, azim):
    fig = plt.figure(figsize=(7, 6), dpi=150); ax = fig.add_subplot(111, projection="3d"); ax.set_proj_type("ortho")
    for i, (n, p) in enumerate(POS.items()):
        tr = load(n) + np.array(p)
        if explode and n != "case_back": tr = tr + np.array([0, 0, i * explode])
        if explode and n == "button_cap": tr = tr + np.array([explode * 1.5, 0, -i * explode])
        nrm = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
        light = np.clip(nrm @ np.array([.4, -.5, .75]), 0, 1) * .6 + .4
        ax.add_collection3d(Poly3DCollection(tr, facecolors=np.array(to_rgb(COL[n]))[None] * light[:, None], edgecolor="none"))
    r = 34; ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_zlim(-2, 2 * r - 2); ax.set_box_aspect((1, 1, 1)); ax.axis("off"); ax.view_init(elev, azim)
    out = ROOT.parent / "images" / f"{name}.png"; out.parent.mkdir(exist_ok=True)
    fig.patch.set_facecolor("#0d1117"); fig.savefig(out, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.2); plt.close(fig)

if __name__ == "__main__":
    draw("cad_assembled", 0, 28, -55); draw("cad_exploded", 9, 22, -55)
