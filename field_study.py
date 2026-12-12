"""Rebuild the public two-strip experiment, plots and synthetic SPICE examples."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

from electrostatics import extract

OUT = Path(__file__).parent / "study"
GAPS = (2, 4, 8, 12, 16, 20)


def strips(gap, density, guard=False):
    """Two 10 um squares, centred, grounded horizontal walls; units below in um."""
    x = np.linspace(-50, 50, 100*density+1)
    y = np.linspace(-30, 30, 60*density+1)
    labels = np.zeros((len(y), len(x)), dtype=int)
    labels[[0, -1]] = 3
    for terminal, direction in [(1, -1), (2, 1)]:
        labels[np.ix_(abs(y) <= 5, abs(x - direction*(gap/2+5)) <= 5)] = terminal
    if guard:
        if gap <= 4:
            raise ValueError("The grounded strip needs a gap wider than 4 um")
        labels[np.ix_(abs(y) <= 5, abs(x) <= 2)] = 3
    return x, y, labels, extract(x*1e-6, y*1e-6, labels, 3.9)


def plot(x, y, labels, solution, name, gap, guard):
    v = solution.potential([1, 0, 0])
    ey, ex = np.gradient(-v, y, x)
    fig, ax = plt.subplots(figsize=(10, 5.3), dpi=150, facecolor="#091525")
    fig.subplots_adjust(left=.078, bottom=.13, right=.983, top=.95)
    ax.set_facecolor("#091525")
    field = ax.pcolormesh(x, y, v, shading="gouraud", cmap="magma", vmin=0, vmax=1)
    ax.contour(x, y, v, np.arange(.1, 1, .1), colors="white", linewidths=.6, alpha=.4)
    ax.streamplot(x, y, np.ma.masked_where(labels != 0, ex),
                  np.ma.masked_where(labels != 0, ey), density=.88,
                  color="#b2efff", linewidth=.68, arrowsize=.75)
    for center, text, width in [(-(gap/2+5), "1 V", 10), (gap/2+5, "0 V", 10)] + ([(0,"G",4)] if guard else []):
        ax.add_patch(Rectangle((center-width/2, -5), width, 10, facecolor="#122339",
                               edgecolor="white", lw=1.4, zorder=5))
        ax.text(center, 0, text, ha="center", va="center", color="white", weight="bold", zorder=6)
    ax.set(aspect="equal", xlim=(-50,50), ylim=(-30,30))
    ax.set_xlabel("x  (µm)", color="white")
    ax.set_ylabel("y  (µm)", color="white")
    bar = fig.colorbar(field, ax=ax, pad=.025, fraction=.045)
    bar.set_label("Potential (V)", color="white", labelpad=9)
    for a in [ax, bar.ax]:
        a.tick_params(colors="#d7e9ff")
        for spine in a.spines.values():
            spine.set_color("#60738a")
    fig.savefig(OUT / (name+".png"))
    plt.close(fig)


def netlists(c):
    # Negative Maxwell off-diagonals give the positive pair capacitances.
    # Multiply by a 1 mm illustrative extrusion length, ignoring end effects.
    ab, ag, bg = -c[0,1]*1e-3, -c[0,2]*1e-3, -c[1,2]*1e-3
    common = (f"* Two-strip model, 1 mm length\n.subckt pair a b ref\n"
              f"Ccouple a b {ab:.10e}\nCleft a ref {ag:.10e}\nCright b ref {bg:.10e}\n"
              ".ends\nXlines left right 0 pair\nRleft left 0 1000\n")
    for name, load in [("connected", "Rright right 0 1000\n"), ("open", "")]:
        (OUT / (name+".sp")).write_text(common+load)


def run():
    OUT.mkdir(exist_ok=True)
    rows = []
    for gap, guard in [(g, False) for g in GAPS] + [(12,True)]:
        name = f"gap-{gap}" + ("-guard" if guard else "")
        x,y,labels,s = strips(gap, 4, guard)
        c = s.capacitance
        if not np.allclose(c, c.T, atol=1e-21, rtol=0) or np.max(abs(c.sum(axis=0))) > 1e-21:
            raise ArithmeticError("Check reciprocity and charge balance")
        row = dict(gap=gap, guard=guard, image=name+".png", coupling=-c[0,1]*1e12,
                   ground=-c[0,2]*1e12, matrix=(c*1e12).tolist())
        rows.append(row)
        print(name, row["coupling"], flush=True)
        plot(x,y,labels,s,name,gap,guard)
        if gap == 12 and not guard:
            netlists(c)
    mesh = []
    for d in [1,2,4,8]:
        c = strips(12,d)[-1].capacitance
        mesh.append(dict(step=1/d, nodes=(100*d+1)*(60*d+1), coupling=-c[0,1]*1e12))
    data = dict(units="pF/m", distance="µm", runs=rows, refinement=mesh)
    (OUT/"results.json").write_text(json.dumps(data, indent=2)+"\n")
    print(mesh)


if __name__ == "__main__":
    run()
