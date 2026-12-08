# Route maps of solutions, in a uniform style for the report.
#
#   depot (DP) = black square, hub (DS) = diamond, customer = circle
#   van routes: one colour per hub; a customer has the colour of the hub that serves it
#   truck routes: thick grey lines, numbered T1, T2, ... on their first leg
#
# Lines are straight segments between the coordinates of the instance (the real roads are not
# known); the cost uses the driving times of the duration matrix, not these lines.
#
# Usage
#   python3 src/plot_solution.py        every solutions/*_greedy.json and *_ils.json, plus greedy
#                                       vs ILS side by side (*_compare), in solutions/plots/
#   python3 src/plot_solution.py -s solutions/03_medium_35pl_ils.json      one solution
# Every figure is written as PNG (300 dpi) and PDF (vector, for the report).

import argparse
import glob
import json
import os

import matplotlib
import matplotlib.pyplot as plt

matplotlib.use("Agg")                      # only write files, never open a window

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PLOTS = os.path.join(ROOT, "solutions", "plots")

# Okabe-Ito palette: distinguishable by colour-blind readers and in grey print
OKABE_ITO = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#000000"]


def use_report_style():
    """Serif fonts and thin lines, like the figures of a paper."""
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "STIX Two Text", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "font.size": 10,
        "axes.titlesize": 10.5,
        "axes.labelsize": 10,
        "legend.fontsize": 9,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "axes.linewidth": 0.7,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "pdf.fonttype": 42,                # embed fonts as TrueType in the PDF
    })


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def hub_colours(hubs):
    """One colour per hub: Okabe-Ito up to 7 hubs, tab20 above."""
    colour = {}
    if len(hubs) <= 7:
        for k in range(len(hubs)):
            colour[hubs[k]] = OKABE_ITO[k]
    else:
        cmap = plt.get_cmap("tab20")
        for k in range(len(hubs)):
            colour[hubs[k]] = cmap(k % cmap.N)
    return colour


def route_paths(sol):
    """The node sequence of every route. Works for our format ("stops") and for the old format
    of the legacy solution ("route")."""
    paths = []
    for r in sol["routes"]:
        if "stops" in r:
            paths.append([s["node"] for s in r["stops"]])
        else:
            paths.append(list(r["route"]))
    return paths


def draw(ax, inst, sol, title):
    """Draw one solution on the axes `ax`. Returns (number of truck routes, number of van routes)."""
    nodes = {}
    for n in inst["nodes"]:
        nodes[n["id"]] = n
    hubs = [n["id"] for n in inst["nodes"] if n["type"] == "DS"]
    colour = hub_colours(hubs)

    def xy(node_id):
        return nodes[node_id]["x"], nodes[node_id]["y"]

    paths = route_paths(sol)
    served_by = {}
    trucks = 0
    vans = 0
    for path in paths:                                   # van routes first (under the trucks)
        if nodes[path[0]]["type"] != "DP":
            vans = vans + 1
            for c in path[1:-1]:
                served_by[c] = path[0]
            ax.plot([xy(p)[0] for p in path], [xy(p)[1] for p in path],
                    color=colour[path[0]], linewidth=0.9, alpha=0.9, zorder=1)
    for path in paths:
        if nodes[path[0]]["type"] == "DP":
            trucks = trucks + 1
            ax.plot([xy(p)[0] for p in path], [xy(p)[1] for p in path],
                    color="0.35", linewidth=2.4, alpha=0.55, solid_capstyle="round", zorder=2)
            (x0, y0), (x1, y1) = xy(path[0]), xy(path[1])
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, f"T{trucks}", fontsize=7.5, ha="center", va="center", zorder=5,
                    bbox={"boxstyle": "round,pad=0.12", "facecolor": "white", "edgecolor": "0.35", "linewidth": 0.5})

    for n in inst["nodes"]:
        if n["type"] == "PL":
            fill = colour.get(served_by.get(n["id"]), "white")
            ax.scatter(n["x"], n["y"], s=16, color=fill, edgecolors="black", linewidths=0.4, zorder=3)
    for h in hubs:
        ax.scatter(*xy(h), marker="D", s=55, color=colour[h], edgecolors="black", linewidths=0.8, zorder=4)
        ax.annotate(h, xy(h), xytext=(4, 4), textcoords="offset points", fontsize=7.5, zorder=6)
    for n in inst["nodes"]:
        if n["type"] == "DP":
            ax.scatter(n["x"], n["y"], marker="s", s=70, color="black", zorder=4)
            ax.annotate(n["id"], (n["x"], n["y"]), xytext=(4, 4), textcoords="offset points", fontsize=7.5, zorder=6)

    ax.set_title(title)
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.set_aspect("equal")
    ax.grid(True, linewidth=0.3, color="0.85")
    ax.set_axisbelow(True)
    return trucks, vans


def legend_entries(inst):
    hubs = [n["id"] for n in inst["nodes"] if n["type"] == "DS"]
    colour = hub_colours(hubs)
    entries = [plt.Line2D([], [], color="0.35", linewidth=2.4, alpha=0.55, label="truck route"),
               plt.Line2D([], [], marker="s", color="black", linestyle="", markersize=6, label="depot (DP)")]
    if len(hubs) <= 7:
        for h in hubs:
            entries.append(plt.Line2D([], [], color=colour[h], linewidth=1.2, marker="D", markersize=5,
                                      markeredgecolor="black", markeredgewidth=0.6, label=f"{h} and its van routes"))
    else:
        entries.append(plt.Line2D([], [], color="0.5", linewidth=1.2, marker="D", markersize=5,
                                  markeredgecolor="black", markeredgewidth=0.6,
                                  label=f"hub and its van routes ({len(hubs)} hubs, one colour each)"))
    return entries


def describe(sol, trucks, vans):
    if "claimed_cost_cents" in sol:
        cost = f"{sol['claimed_cost_cents'] / 100:,.2f}".replace(",", " ")
        return f"{cost} €, {trucks} truck and {vans} van routes"
    return f"{trucks} truck and {vans} van routes"


def plot_panels(instance_path, panels, out_base):
    """panels = [(label, solution path), ...] drawn side by side, e.g. ("Greedy", ...), ("ILS", ...).
    Each panel is titled "(a) label: cost, routes"."""
    inst = read_json(instance_path)
    fig, axes = plt.subplots(1, len(panels), figsize=(4.6 * len(panels), 4.9), squeeze=False)
    for k in range(len(panels)):
        label, path = panels[k]
        sol = read_json(path)
        ax = axes[0][k]
        trucks, vans = draw(ax, inst, sol, "")
        prefix = f"({chr(ord('a') + k)}) " if len(panels) > 1 else ""
        ax.set_title(f"{prefix}{label}: {describe(sol, trucks, vans)}")
        if k > 0:
            ax.set_ylabel("")
    entries = legend_entries(inst)
    fig.legend(handles=entries, loc="lower center", ncol=min(len(entries), 6), frameon=False,
               bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, out_base)


def save(fig, out_base):
    os.makedirs(os.path.dirname(out_base), exist_ok=True)
    fig.savefig(out_base + ".png")
    fig.savefig(out_base + ".pdf")
    plt.close(fig)


def instance_for(solution_path):
    """solutions/03_medium_35pl_ils.json -> data/instances/instance_03_medium_35pl.json
    (data/cleaned/... for our cleaned instances)."""
    name = os.path.basename(solution_path)
    for end in ("_ils.json", "_greedy.json"):
        if name.endswith(end):
            name = name[:-len(end)]
    folder = "cleaned" if name.endswith("_clean") else "instances"
    return os.path.join(ROOT, "data", folder, f"instance_{name}.json")


def main():
    ap = argparse.ArgumentParser(description="Route maps of our solutions, written to solutions/plots/")
    ap.add_argument("--solution", "-s", help="one solution file (default: all of them)")
    ap.add_argument("--instance", "-i", help="its instance file (default: found from the solution name)")
    args = ap.parse_args()
    use_report_style()

    if args.solution:
        out = os.path.join(PLOTS, os.path.basename(args.solution).replace(".json", ""))
        plot_panels(args.instance or instance_for(args.solution), [("Solution", args.solution)], out)
        print("written", os.path.relpath(out, ROOT) + ".png/.pdf")
        return

    for s in sorted(glob.glob(os.path.join(ROOT, "solutions", "*_greedy.json")) +
                    glob.glob(os.path.join(ROOT, "solutions", "*_ils.json"))):
        label = "Greedy" if s.endswith("_greedy.json") else "ILS"
        out = os.path.join(PLOTS, os.path.basename(s).replace(".json", ""))
        plot_panels(instance_for(s), [(label, s)], out)
        print("written", os.path.relpath(out, ROOT) + ".png/.pdf")
    for ils in sorted(glob.glob(os.path.join(ROOT, "solutions", "*_ils.json"))):
        greedy = ils.replace("_ils.json", "_greedy.json")
        if os.path.exists(greedy):
            out = os.path.join(PLOTS, os.path.basename(ils).replace("_ils.json", "_compare"))
            plot_panels(instance_for(ils), [("Greedy", greedy), ("ILS", ils)], out)
            print("written", os.path.relpath(out, ROOT) + ".png/.pdf")


if __name__ == "__main__":
    main()
