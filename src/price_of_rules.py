"""What do the Group 1 hub rules cost Titan? A what-if experiment for the report.

The Group 1 rules (at least 2 van routes per hub, at most ceil(t/2) of the t van routes) are a
business agreement, not a physical limit. Here we run the same ILS (same seeds, same time limit)
with these two rules switched off (Solver.group1 = False) and compare with solutions/ils_summary.md.
The difference is the daily price of the agreement. Everything else (capacity, time windows,
shifts, stock, trucks) is still checked. These plans are NOT valid submissions: the validator
rejects them because they break the Group 1 rules. They are only used for the comparison.

Usage
  python3 src/price_of_rules.py [--time-limit 60] [--seeds 0 1 2 3 4] [--workers 8]
Output: solutions/price_of_rules.csv (one line per instance: best and mean cost without the rules)
"""
import argparse
import csv
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ils import ILS  # noqa: E402
from instance_tools import load_instance  # noqa: E402
from run_ils_all import DATA, INSTANCES, OUT, short  # noqa: E402


def run(job):
    path, seed, limit = job
    ils = ILS(load_instance(os.path.join(DATA, path)), limit, seed)
    ils.solver.group1 = False                     # switch the two Group 1 rules off
    cost, plan, _ = ils.solve()
    return path, seed, cost, len(plan[0]), len(plan[1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--time-limit", type=float, default=60.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    todo = [p for p in INSTANCES if len(load_instance(os.path.join(DATA, p)).hubs) > 1]   # 1 hub: no rule
    with Pool(args.workers) as pool:
        results = pool.map(run, [(p, s, args.time_limit) for p in todo for s in args.seeds])

    with open(os.path.join(OUT, "price_of_rules.csv"), "w", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["instance", "best_cents_without_rules", "mean_cents_without_rules", "trucks", "vans"])
        for path in todo:
            runs = [r for r in results if r[0] == path]
            best = min(runs, key=lambda r: (r[2], r[1]))
            mean = sum(r[2] for r in runs) / len(runs)
            w.writerow([short(path), best[2], round(mean), best[3], best[4]])
            print(short(path), best[2] / 100, round(mean) / 100, best[3], best[4])


if __name__ == "__main__":
    main()
