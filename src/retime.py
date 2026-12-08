"""Robust timing: give the customers a safety margin, at zero cost.

Our solvers let every van leave as late as possible (Solver.latest_departure), so that it never
waits. The cost does not depend on departure times (only on driving minutes), but late
departures put many arrivals exactly on the closing time of a window: the smallest traffic delay
makes the customer late.

This script keeps every route (same customers, same order, same trucks, so the same cost) and
only moves van departures earlier, by up to MARGIN minutes, when that is still feasible:
  - the van does not leave before the hub opens (27) or before a truck can have brought stock (33)
  - the shift, waiting included, stays <= 480 min (28)
  - the stock check of the whole plan still passes (29)-(33)
  - every time window still holds (26), (27)
Each van takes the largest move in [0, MARGIN] that keeps the plan feasible, one van after the
other. The price is some waiting time for the drivers (not charged in the cost model).

  python3 src/retime.py        rewrites solutions/*_ils.json and *_greedy.json in place
                               (only if the validator accepts the new plan at the same cost)
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from evaluate_solution import evaluate_solution  # noqa: E402
from greedy_nn import Solver, to_json  # noqa: E402
from instance_tools import load_instance  # noqa: E402
from plot_solution import instance_for  # noqa: E402

MARGIN = 30


def read_plan(inst, sol):
    """Van routes [(hub, stops)] of a saved solution with the solver's own schedule (latest
    departure), and the truck routes planned for them, as the solver did. Starting from the solver's
    schedule (and not from the saved times) means that running this script twice gives the same
    result. The cost is checked against the saved one below."""
    s = Solver(inst)
    vans = []
    for r in sol["routes"]:
        nodes = [x["node"] for x in r["stops"]]
        if nodes[0] != inst.dp:
            vans.append((nodes[0], s.schedule(nodes[0], nodes[1:-1])))
    return s, vans, s.plan_trucks(vans)


def retime(s, vans, trips, margin=MARGIN):
    I = s.I
    vans = list(vans)
    for k in range(len(vans)):
        hub, stops = vans[k]
        seq = [c for c, _, _ in stops[1:-1]]
        dep = stops[0][2]
        for move in range(margin, 0, -1):
            d = dep - move
            if d < I.open(hub) or d < s.ready[hub]:
                continue
            new = s.simulate(hub, seq, d)
            if new is None or new[-1][1] - d > I.dmax_v:
                continue
            trial = vans[:k] + [(hub, new)] + vans[k + 1:]
            if len(s.short_hubs(trips, trial)) == 0:
                vans = trial
                break
    return vans


def main():
    for path in sorted(glob.glob(os.path.join(HERE, "..", "solutions", "*_ils.json")) +
                       glob.glob(os.path.join(HERE, "..", "solutions", "*_greedy.json"))):
        ipath = instance_for(path)
        inst = load_instance(ipath)
        with open(path, encoding="utf-8") as f:
            sol = json.load(f)
        s, vans, trips = read_plan(inst, sol)
        if to_json(inst, trips, vans)["claimed_cost_cents"] != sol["claimed_cost_cents"]:
            print("skipped (truck plan differs)", os.path.basename(path))
            continue
        new = to_json(inst, trips, retime(s, vans, trips), sol["team_name"], sol["api_key"])
        with open(ipath, encoding="utf-8") as f:
            check = evaluate_solution(json.load(f), new)
        if not check["isValid"] or new["claimed_cost_cents"] != sol["claimed_cost_cents"]:
            print("skipped (not valid after retiming)", os.path.basename(path))
            continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(new, f, indent=2)
        print("retimed", os.path.basename(path), new["claimed_cost_cents"] / 100, "EUR, valid")


if __name__ == "__main__":
    main()
