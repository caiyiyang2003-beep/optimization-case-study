"""Sensitivity tests behind the design choices of the paper (Section "Design choices").

  A. Do we need the ILS? greedy / greedy + local search only (the VND of the ILS, no perturbation)
     / ILS, on every instance.
  B. Why 60 s? Best cost of the saved ILS run after 1, 5, 10, 20, 30 and 60 s (search logs).
  C. Why a 30 min margin and a 20 % delay test? Robust timing with a margin of 0 to 60 min,
     tested with van legs 10 % to 40 % longer: customers on time and driver waiting added.
  D. Why tolerance 1.02 and 10 % removed? ILS with other values, on 4 instances, 3 seeds x 30 s.
     Slow (about 5 min): run with --ils-params; the result is saved in solutions/sensitivity_ils.csv
     and reused afterwards.

  python3 src/sensitivity.py [--ils-params]     -> solutions/sensitivity.md
"""
import argparse
import csv
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from business_metrics import late_if_slower, read_json  # noqa: E402
from ils import ILS  # noqa: E402
from instance_tools import load_instance  # noqa: E402
from make_figures import INSTANCES, ils_summary, instance_path  # noqa: E402
from retime import read_plan, retime  # noqa: E402

SOL = os.path.join(HERE, "..", "solutions")
PARAMS_CSV = os.path.join(SOL, "sensitivity_ils.csv")


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(lines)


def eur(x):
    return f"{x:,.2f}".replace(",", " ")


# ---------------------------------------------------------------- A. greedy / local search / ILS

def part_a():
    summary = ils_summary()
    rows = []
    tot = [0, 0, 0, 0]
    for name, label, folder in INSTANCES:
        inst = load_instance(instance_path(name, folder))
        greedy = read_json(os.path.join(SOL, f"{name}_greedy.json"))["claimed_cost_cents"] / 100
        ils = ILS(inst, time_limit=60, seed=0, max_iterations=0)    # 0 iterations = greedy + VND only
        ls = ils.solve()[0] / 100
        best, worst = summary[name][1], summary[name][2]
        for k, v in enumerate((greedy, ls, best, worst)):
            tot[k] += v
        rows.append([label, eur(greedy), eur(ls), eur(best), eur(worst),
                     f"{100 * (ls - best) / best:.1f} %"])
    rows.append(["**All**", eur(tot[0]), eur(tot[1]), eur(tot[2]), eur(tot[3]),
                 f"{100 * (tot[1] - tot[2]) / tot[2]:.1f} %"])
    return ["## A. Greedy, greedy + local search, ILS (EUR per day)", "",
            "Local search = the VND of our ILS (2-opt + swap, best improvement) run once from the greedy "
            "plan until no move improves it. Last column: how much more the local-search plan costs "
            "than the best ILS plan.", "",
            table(["Instance", "Greedy", "Greedy + local search", "ILS best", "ILS worst", "Local search vs ILS"], rows),
            ""]


# ---------------------------------------------------------------- B. time limit

def part_b():
    marks = [1, 5, 10, 20, 30, 60]
    rows = []
    for name, label, _ in INSTANCES:
        t, best = [], []
        with open(os.path.join(SOL, f"{name}_ils_progress.csv"), encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter=";"):
                t.append(float(row["elapsed"]))
                best.append(int(row["best"]))
        final = best[-1]
        cells = []
        for m in marks:
            seen = [b for tt, b in zip(t, best) if tt <= m]
            cells.append(f"{100 * (seen[-1] - final) / final:.1f} %" if seen else "-")
        rows.append([label] + cells)
    return ["## B. Time limit: best cost after t seconds, above the final cost of the run", "",
            "From the search log of the best of the 5 runs (solutions/*_ils_progress.csv).", "",
            table(["Instance"] + [f"{m} s" for m in marks], rows), ""]


# ---------------------------------------------------------------- C. margin and delay

def part_c():
    margins = [0, 15, 30, 45, 60]
    delays = [1.10, 1.20, 1.30, 1.40]
    late = {(m, d): 0 for m in margins for d in delays}
    wait = {m: 0.0 for m in margins}
    n = 0
    for name, label, folder in INSTANCES:
        inst = load_instance(instance_path(name, folder))
        sol = read_json(os.path.join(SOL, f"{name}_ils.json"))
        s, vans, trips = read_plan(inst, sol)                 # solver's schedule: latest departures
        n += len(inst.customers)
        base_hours = sum(st[-1][1] - st[0][2] for _, st in vans) / 60
        for m in margins:
            timed = retime(s, vans, trips, m) if m > 0 else vans
            wait[m] += sum(st[-1][1] - st[0][2] for _, st in timed) / 60 - base_hours
            for d in delays:
                for hub, st in timed:
                    late[(m, d)] += late_if_slower(inst, hub, [c for c, _, _ in st[1:-1]], st[0][2], d)
    rows = []
    for m in margins:
        rows.append([f"{m} min" + (" (solver)" if m == 0 else "")] +
                    [f"{100 * (n - late[(m, d)]) / n:.0f} %" for d in delays] + [f"{wait[m]:.1f}"])
    return ["## C. Safety margin of robust timing, against delays (all 10 instances, "
            f"{n} customers)", "",
            "Share of customers on time if every van leg takes 10 % to 40 % longer (vans leave at the "
            "planned time), and driver hours of waiting added by the earlier departures. Same routes, "
            "same cost on every line.", "",
            table(["Margin target", "+10 %", "+20 %", "+30 %", "+40 %", "Waiting added (h)"], rows), ""], late, wait, n


# ---------------------------------------------------------------- D. ILS parameters

D_INSTANCES = [("instances", "03_medium_35pl"), ("instances", "06_micro_hubs_18ds"),
               ("cleaned", "09_urban_64pl_clean"), ("instances", "10_metropolis_75pl")]
D_CONFIGS = [(1.00, 0.10), (1.01, 0.10), (1.02, 0.10), (1.05, 0.10), (1.02, 0.05), (1.02, 0.20)]
D_SEEDS = [0, 1, 2]


def run_d(job):
    folder, name, tol, share, seed = job
    inst = load_instance(instance_path(name, folder))
    k = max(2, round(share * len(inst.customers)))
    return folder, name, tol, share, seed, ILS(inst, 30, seed, k=k, tolerance=tol).solve()[0]


def compute_d():
    jobs = [(f, n, tol, sh, s) for f, n in D_INSTANCES for tol, sh in D_CONFIGS for s in D_SEEDS]
    with Pool(8) as pool:
        res = pool.map(run_d, jobs)
    with open(PARAMS_CSV, "w", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["instance", "tolerance", "removed", "seed", "cost_cents"])
        for folder, name, tol, share, seed, cost in res:
            w.writerow([name, tol, share, seed, cost])


def part_d():
    if not os.path.exists(PARAMS_CSV):
        return ["## D. ILS parameters", "", "Not run yet: python3 src/sensitivity.py --ils-params", ""]
    cost = {}
    with open(PARAMS_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            cost.setdefault((r["instance"], float(r["tolerance"]), float(r["removed"])), []).append(int(r["cost_cents"]))
    names = [n for _, n in D_INSTANCES]
    best_mean = {n: min(sum(v) / len(v) for (i, _, _), v in cost.items() if i == n) for n in names}
    rows = []
    for tol, share in D_CONFIGS:
        cells, gaps = [], []
        for n in names:
            v = cost[(n, tol, share)]
            mean = sum(v) / len(v)
            gaps.append((mean - best_mean[n]) / best_mean[n])
            cells.append(f"{mean / 100:.2f}")
        rows.append([f"{tol:.2f}", f"{100 * share:.0f} %"] + cells + [f"{100 * sum(gaps) / len(gaps):.2f} %"])
    return ["## D. ILS parameters: acceptance tolerance and share of customers removed", "",
            f"Mean cost (EUR) over {len(D_SEEDS)} seeds, 30 s per run. Last column: mean gap to the best "
            "configuration of each instance (lower is better).", "",
            table(["Tolerance", "Removed", *names, "Mean gap"], rows), ""]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ils-params", action="store_true", help="run part D (about 5 min)")
    args = ap.parse_args()
    if args.ils_params:
        compute_d()
    out = ["# Sensitivity tests", "", "Written by src/sensitivity.py.", ""]
    out += part_a()
    out += part_b()
    out += part_c()[0]
    out += part_d()
    with open(os.path.join(SOL, "sensitivity.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
