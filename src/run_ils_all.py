"""Run the ILS on every solvable instance with several random seeds.

For each instance (the 6 valid ones and our cleaned 05, 07, 08, 09) and each seed, run the ILS
with a time limit. The best run of each instance is written to solutions/<name>_ils.json (with
its search log *_ils_progress.csv) and checked with the course validator. The table with the
mean, best and worst cost over the seeds goes to solutions/ils_summary.md.

Runs are independent, so several run at the same time (--workers); keep it at or below the
number of CPU cores, or every run gets less CPU time than its time limit suggests.

Usage
  python3 src/run_ils_all.py [--time-limit 60] [--seeds 0 1 2 3 4] [--workers 8]
"""
import argparse
import csv
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from evaluate_solution import evaluate_solution  # noqa: E402
from greedy_nn import Solver, to_json  # noqa: E402
from ils import ILS  # noqa: E402
from instance_tools import load_instance, simple_lower_bound  # noqa: E402

DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "..", "solutions")
INSTANCES = ["instances/instance_01_toy_2pl.json", "instances/instance_02_small_easy_8pl.json",
             "instances/instance_03_medium_35pl.json", "instances/instance_04_district_50pl.json",
             "cleaned/instance_05_suburban_52pl_clean.json", "instances/instance_06_micro_hubs_18ds.json",
             "cleaned/instance_07_regional_58pl_clean.json", "cleaned/instance_08_legacy_crm_60pl_clean.json",
             "cleaned/instance_09_urban_64pl_clean.json", "instances/instance_10_metropolis_75pl.json"]


def short(path):
    """data/instances/instance_03_medium_35pl.json -> 03_medium_35pl"""
    return os.path.basename(path).replace("instance_", "").replace(".json", "")


def run(job):
    """One ILS run; returns its cost, iterations, plan and search log."""
    path, seed, limit = job
    ils = ILS(load_instance(os.path.join(DATA, path)), limit, seed)
    cost, plan, iterations = ils.solve()
    return path, seed, cost, iterations, plan, ils.log


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--time-limit", type=float, default=60.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    with Pool(args.workers) as pool:
        results = pool.map(run, [(p, s, args.time_limit) for p in INSTANCES for s in args.seeds])

    head = ["Instance", "Greedy (EUR)", "ILS mean (EUR)", "ILS best (EUR)", "ILS worst (EUR)", "Best seed",
            "Truck / van routes", "Lower bound (EUR)", "Gap (best)", "Mean iterations", "Validator"]
    rows = []
    for path in INSTANCES:
        runs = [r for r in results if r[0] == path]
        inst = load_instance(os.path.join(DATA, path))
        _, seed, best, _, plan, log = min(runs, key=lambda r: (r[2], r[1]))      # best cost, then lowest seed
        costs = [r[2] for r in runs]

        sol = to_json(inst, *plan)
        name = short(path)
        with open(os.path.join(OUT, f"{name}_ils.json"), "w", encoding="utf-8") as f:
            json.dump(sol, f, indent=2)
        with open(os.path.join(OUT, f"{name}_ils_progress.csv"), "w", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["iter", "elapsed", "current", "candidate", "best", "accepted", "vnd_steps"])
            w.writerows(log)
        with open(os.path.join(DATA, path), encoding="utf-8") as f:
            check = evaluate_solution(json.load(f), sol)

        trips, vans = Solver(inst).solve()
        greedy = to_json(inst, trips, vans)["claimed_cost_cents"]
        lb = simple_lower_bound(inst, 2 if len(inst.hubs) > 1 else 0)
        rows.append([name, f"{greedy / 100:.2f}", f"{sum(costs) / len(costs) / 100:.2f}", f"{best / 100:.2f}",
                     f"{max(costs) / 100:.2f}", seed, f"{len(plan[0])} / {len(plan[1])}", f"{lb / 100:.2f}",
                     f"{100 * (best - lb) / lb:.1f} %", round(sum(r[3] for r in runs) / len(runs)),
                     "OK" if check["isValid"] else "NOT VALID"])

    table = "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                      ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])
    text = (f"# ILS results\n\n{len(args.seeds)} seeds ({', '.join(map(str, args.seeds))}), "
            f"{args.time_limit:.0f} s per run, {args.workers} runs at a time. Instances 05, 07, 08 and 09 "
            "are our cleaned versions (data/cleaned/). Gap = (best - lower bound) / lower bound, with the "
            "simple lower bound of instance_tools.py. The best run of each instance is saved as "
            "solutions/<instance>_ils.json.\n\n" + table + "\n")
    with open(os.path.join(OUT, "ils_summary.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
