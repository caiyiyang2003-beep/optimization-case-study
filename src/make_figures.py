# Figures of the report, written to report/figures/ (PNG 300 dpi + PDF).
#
#   fig1_routes_medium      medium instance: (a) legacy, (b) greedy, (c) ILS
#   fig2_cost_vs_bound      every instance: cost / lower bound, greedy and ILS (range over the seeds)
#   fig3_convergence        ILS search: current and best cost over time, 4 instances
#   fig4_tuning             VND neighbourhood pairs: mean gap over 5 seeds (stage C of tune_vnd.py)
#   fig5_routes_metropolis  largest instance: (a) greedy, (b) ILS
#   fig6_business_value     (a) saving against greedy, best and worst seed; (b) customers on time
#                           if every van leg takes 20 % longer, before and after robust timing
#   fig7_price_of_rules     daily cost of the Group 1 hub rules (src/price_of_rules.py)
#   fig8_design_choices     (a) greedy / local search only / ILS; (b) customers on time against the
#                           delay, for several safety margins (src/sensitivity.py, parts A and C)
#
# Run src/run_all.py, src/run_ils_all.py, src/retime.py, src/tune_vnd.py and src/price_of_rules.py
# first (their outputs are read here).
#   python3 src/make_figures.py

import csv
import json
import os
import sys

import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instance_tools import load_instance, simple_lower_bound  # noqa: E402
from plot_solution import ROOT, plot_panels, save, use_report_style  # noqa: E402

OUT = os.path.join(ROOT, "report", "figures")
SOL = os.path.join(ROOT, "solutions")

# instance name, short label, folder of the instance file
INSTANCES = [("01_toy_2pl", "01 toy", "instances"), ("02_small_easy_8pl", "02 small", "instances"),
             ("03_medium_35pl", "03 medium", "instances"), ("04_district_50pl", "04 district", "instances"),
             ("05_suburban_52pl_clean", "05 suburban*", "cleaned"), ("06_micro_hubs_18ds", "06 micro-hubs", "instances"),
             ("07_regional_58pl_clean", "07 regional*", "cleaned"), ("08_legacy_crm_60pl_clean", "08 legacy CRM*", "cleaned"),
             ("09_urban_64pl_clean", "09 urban*", "cleaned"), ("10_metropolis_75pl", "10 metropolis", "instances")]


def instance_path(name, folder):
    return os.path.join(ROOT, "data", folder, f"instance_{name}.json")


def ils_summary():
    """{instance: (mean, best, worst)} in EUR, from solutions/ils_summary.md."""
    out = {}
    with open(os.path.join(SOL, "ils_summary.md"), encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) > 5 and cells[0][:2].isdigit():
                out[cells[0]] = (float(cells[2]), float(cells[3]), float(cells[4]))
    return out


def fig1_routes_medium():
    inst = instance_path("03_medium_35pl", "instances")
    plot_panels(inst, [("Legacy, 27 violations, 2 541.20 € (V2)",
                        os.path.join(ROOT, "data", "medium_35pl", "solution_legacy_medium_35pl.json")),
                       ("Greedy", os.path.join(SOL, "03_medium_35pl_greedy.json")),
                       ("ILS", os.path.join(SOL, "03_medium_35pl_ils.json"))],
                os.path.join(OUT, "fig1_routes_medium"))


def fig2_cost_vs_bound():
    summary = ils_summary()
    labels, greedy, best, worst, mean = [], [], [], [], []
    for name, label, folder in INSTANCES:
        inst = load_instance(instance_path(name, folder))
        lb = simple_lower_bound(inst, 2 if len(inst.hubs) > 1 else 0) / 100
        with open(os.path.join(SOL, f"{name}_greedy.json"), encoding="utf-8") as f:
            g = json.load(f)["claimed_cost_cents"] / 100
        m, b, w = summary[name]
        labels.append(label)
        greedy.append(g / lb)
        mean.append(m / lb)
        best.append(b / lb)
        worst.append(w / lb)

    fig, ax = plt.subplots(figsize=(6.3, 3.9))
    y = list(range(len(labels)))[::-1]
    for k in range(len(labels)):
        ax.plot([best[k], worst[k]], [y[k], y[k]], color="#0072B2", linewidth=2.2, alpha=0.35, solid_capstyle="round")
    ax.scatter(greedy, y, marker="o", facecolors="white", edgecolors="black", s=28, label="greedy (nearest neighbour)", zorder=3)
    ax.scatter(best, y, marker="D", color="#0072B2", s=22, label="ILS, best of 5 seeds", zorder=3)
    ax.scatter(mean, y, marker="|", color="#0072B2", s=60, label="ILS, mean of 5 seeds (bar: best to worst)", zorder=3)
    ax.axvline(1.0, color="0.3", linewidth=0.8, linestyle="--", label="lower bound (cost = bound)")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_ylim(-0.8, len(labels) - 0.4)
    ax.set_xlabel("cost / lower bound")
    ax.set_xlim(0.98, max(greedy) + 0.08)
    ax.grid(True, axis="x", linewidth=0.3, color="0.85")
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.tight_layout()
    save(fig, os.path.join(OUT, "fig2_cost_vs_bound"))


def read_progress(name):
    """(elapsed seconds, current cost, best cost) of the saved ILS run, from its search log."""
    t, cur, best = [], [], []
    with open(os.path.join(SOL, f"{name}_ils_progress.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            t.append(float(row["elapsed"]))
            cur.append(float(row["current"]) / 100)
            best.append(float(row["best"]) / 100)
    return t, cur, best


def fig3_convergence():
    chosen = [("03_medium_35pl", "(a) 03 medium"), ("04_district_50pl", "(b) 04 district"),
              ("06_micro_hubs_18ds", "(c) 06 micro-hubs"), ("10_metropolis_75pl", "(d) 10 metropolis")]
    fig, axes = plt.subplots(2, 2, figsize=(6.6, 4.8))
    for k in range(len(chosen)):
        name, title = chosen[k]
        ax = axes[k // 2][k % 2]
        t, cur, best = read_progress(name)
        ax.plot(t, cur, color="0.65", linewidth=0.5, label="current solution")
        ax.step(t, best, where="post", color="#0072B2", linewidth=1.3, label="best solution")
        ax.set_title(title)
        ax.set_xlabel("time (s)")
        ax.set_ylabel("cost (€)")
        ax.grid(True, linewidth=0.3, color="0.85")
        ax.set_axisbelow(True)
        low, high = min(best), max(best)
        ax.set_ylim(low - 0.02 * low, high + 0.06 * high)
    axes[0][0].legend(frameon=False, fontsize=8, loc="upper right")
    fig.tight_layout()
    save(fig, os.path.join(OUT, "fig3_convergence"))


def fig4_tuning():
    """Stage C of solutions/vnd_comparison.md: mean gap to the best mean, per neighbourhood pair."""
    pairs, gaps = [], []
    inside = False
    with open(os.path.join(SOL, "vnd_comparison.md"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("### Stage C"):
                inside = True
            elif inside and line.startswith("|") and "%" in line:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                pairs.append(cells[0].replace("two_opt_star", "2-opt*").replace("two_opt", "2-opt")
                             .replace("or_opt", "Or-opt").replace("relocate", "relocate").replace(" + ", " + "))
                gaps.append(float(cells[-1].rstrip("%")))
    fig, ax = plt.subplots(figsize=(5.6, 2.9))
    y = list(range(len(pairs)))[::-1]
    colours = ["#0072B2" if k == 0 else "0.6" for k in range(len(pairs))]
    ax.barh(y, gaps, color=colours, height=0.6)
    for k in range(len(pairs)):
        ax.text(gaps[k] + 0.04, y[k], f"{gaps[k]:.2f} %", va="center", fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(pairs)
    ax.set_xlabel("mean gap to the best mean cost (%), 5 seeds × 60 s, 6 instances")
    ax.set_xlim(0, max(gaps) * 1.18)
    ax.grid(True, axis="x", linewidth=0.3, color="0.85")
    ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, os.path.join(OUT, "fig4_tuning"))


def fig5_routes_metropolis():
    inst = instance_path("10_metropolis_75pl", "instances")
    plot_panels(inst, [("Greedy", os.path.join(SOL, "10_metropolis_75pl_greedy.json")),
                       ("ILS", os.path.join(SOL, "10_metropolis_75pl_ils.json"))],
                os.path.join(OUT, "fig5_routes_metropolis"))


def fig6_business_value():
    from business_metrics import plan_indicators, read_json   # imported here: it imports this file
    summary = ils_summary()
    labels, best, worst, before, after = [], [], [], [], []
    for name, label, folder in INSTANCES:
        p = instance_path(name, folder)
        k = plan_indicators(load_instance(p), read_json(p), read_json(os.path.join(SOL, f"{name}_ils.json")))
        with open(os.path.join(SOL, f"{name}_greedy.json"), encoding="utf-8") as f:
            g = json.load(f)["claimed_cost_cents"] / 100
        labels.append(label)
        best.append(100 * (1 - summary[name][1] / g))
        worst.append(100 * (1 - summary[name][2] / g))
        before.append(100 * k["on_time_slower_before"])
        after.append(100 * k["on_time_slower"])

    fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 4.0), sharey=True)
    y = list(range(len(labels)))[::-1]
    h = 0.38
    a.barh([v + h / 2 for v in y], best, height=h, color="#0072B2", label="best of 5 seeds")
    a.barh([v - h / 2 for v in y], worst, height=h, color="#56B4E9", label="worst of 5 seeds")
    a.set_yticks(y)
    a.set_yticklabels(labels)
    a.set_xlabel("cost saved against greedy (%)")
    a.set_title("(a) Saving, also in the worst run")
    a.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    b.barh([v + h / 2 for v in y], before, height=h, color="0.7", label="latest departure")
    b.barh([v - h / 2 for v in y], after, height=h, color="#009E73", label="robust timing (same cost)")
    b.set_xlabel("customers on time, van legs +20 % (%)")
    b.set_title("(b) Reliability under traffic delays")
    b.set_xlim(0, 105)
    b.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1)
    for ax in (a, b):
        ax.grid(True, axis="x", linewidth=0.3, color="0.85")
        ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, os.path.join(OUT, "fig6_business_value"))


def fig7_price_of_rules():
    path = os.path.join(SOL, "price_of_rules.csv")
    if not os.path.exists(path):
        print("skipped fig7: run src/price_of_rules.py first")
        return
    summary = ils_summary()
    labels = {name: label for name, label, _ in INSTANCES}
    names, price = [], []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            with_rules = summary[r["instance"]][1]
            names.append(labels[r["instance"]])
            price.append(with_rules - int(r["best_cents_without_rules"]) / 100)
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    y = list(range(len(names)))[::-1]
    ax.barh(y, price, color=["#D55E00" if p > 0 else "0.6" for p in price], height=0.6)
    for k in range(len(names)):
        ax.text(price[k] + (8 if price[k] >= 0 else -8), y[k], f"{price[k]:.0f} €",
                va="center", ha="left" if price[k] >= 0 else "right", fontsize=8)
    ax.axvline(0, color="0.3", linewidth=0.7)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xlabel("extra cost per day caused by the Group 1 hub rules (€)")
    low, high = min(price + [0]), max(price + [0])
    ax.set_xlim(low - 0.25 * (high - low) - 10, high + 0.25 * (high - low) + 10)
    ax.grid(True, axis="x", linewidth=0.3, color="0.85")
    ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, os.path.join(OUT, "fig7_price_of_rules"))


def fig8_design_choices():
    from sensitivity import part_c                            # imported here: it imports this file
    from ils import ILS
    summary = ils_summary()
    labels, greedy, ls = [], [], []
    for name, label, folder in INSTANCES:
        inst = load_instance(instance_path(name, folder))
        best = summary[name][1]
        with open(os.path.join(SOL, f"{name}_greedy.json"), encoding="utf-8") as f:
            g = json.load(f)["claimed_cost_cents"] / 100
        local = ILS(inst, time_limit=60, seed=0, max_iterations=0).solve()[0] / 100
        labels.append(label)
        greedy.append(100 * (g - best) / best)
        ls.append(100 * (local - best) / best)
    _, late, _, n = part_c()
    margins = sorted({m for m, _ in late})
    delays = sorted({d for _, d in late})

    fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 3.7), gridspec_kw={"width_ratios": [1.1, 1]})
    y = list(range(len(labels)))[::-1]
    h = 0.38
    a.barh([v + h / 2 for v in y], greedy, height=h, color="0.7", label="greedy")
    a.barh([v - h / 2 for v in y], ls, height=h, color="#E69F00", label="greedy + local search")
    a.set_yticks(y)
    a.set_yticklabels(labels)
    a.set_xlabel("cost above the best ILS plan (%)")
    a.set_title("(a) Is a local search enough?")
    a.legend(frameon=False, fontsize=8, loc="lower right")
    a.grid(True, axis="x", linewidth=0.3, color="0.85")
    a.set_axisbelow(True)
    styles = {0: ("0.5", "--"), 15: ("#56B4E9", "-"), 30: ("#009E73", "-"), 45: ("#0072B2", "-"), 60: ("#000000", ":")}
    for m in margins:
        colour, ls_ = styles.get(m, ("0.3", "-"))
        b.plot([round(100 * (d - 1)) for d in delays], [100 * (n - late[(m, d)]) / n for d in delays],
               color=colour, linestyle=ls_, marker="o", markersize=3.5, linewidth=1.3 if m == 30 else 1.0,
               label=f"{m} min" + (" (solver)" if m == 0 else ""))
    b.set_xlabel("extra time on every van leg (%)")
    b.set_ylabel("customers on time (%)")
    b.set_title("(b) Safety margin against delays")
    b.set_xticks([round(100 * (d - 1)) for d in delays])
    b.legend(title="margin target", frameon=False, fontsize=8, title_fontsize=8, loc="center right")
    b.grid(True, linewidth=0.3, color="0.85")
    b.set_axisbelow(True)
    fig.tight_layout()
    save(fig, os.path.join(OUT, "fig8_design_choices"))


def main():
    use_report_style()
    fig1_routes_medium()
    fig2_cost_vs_bound()
    fig3_convergence()
    fig4_tuning()
    fig5_routes_metropolis()
    fig6_business_value()
    fig7_price_of_rules()
    fig8_design_choices()
    for f in sorted(os.listdir(OUT)):
        print("written", os.path.join("report", "figures", f))


if __name__ == "__main__":
    main()
