# Audit of the legacy solution of the medium instance: the evidence behind the root-cause table
# of the Doc (tab "violations classified", section "Root-cause analysis").
#
#   python3 src/audit_legacy.py
#
# The legacy file uses an old format: each route is a list of nodes ("route") with one
# "departure_time", and the truck route says how much it unloads at each hub ("delivered_to_ds").

import copy
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from evaluate_solution import evaluate_solution  # noqa: E402
from greedy_nn import Solver  # noqa: E402
from instance_tools import load_instance  # noqa: E402

INSTANCE = os.path.join(HERE, "..", "data", "instances", "instance_03_medium_35pl.json")
LEGACY = os.path.join(HERE, "..", "data", "medium_35pl", "solution_legacy_medium_35pl.json")


def hhmm(t):
    return f"{t // 60:02d}:{t % 60:02d}"


def main():
    I = load_instance(INSTANCE)
    s = Solver(I)
    with open(INSTANCE, encoding="utf-8") as f:
        raw_instance = json.load(f)
    with open(LEGACY, encoding="utf-8") as f:
        legacy = json.load(f)

    # 1. what the course validator says, with the cost method of the file (V1) and with V2
    res = evaluate_solution(raw_instance, legacy)
    print(f"Validator: {len(res['violations'])} violations, cost {res['calculatedCostEur']:.2f} EUR (V1)")
    v2 = copy.deepcopy(legacy)
    v2["version"] = "2"
    print(f"Same routes priced with the official method V2: {evaluate_solution(raw_instance, v2)['calculatedCostEur']:.2f} EUR")

    trucks = [r for r in legacy["routes"] if r["route"][0] == I.dp]
    vans = [r for r in legacy["routes"] if r["route"][0] != I.dp]

    # 2. trucks: when each hub gets its goods, and the total load
    print("\nTrucks")
    for r in trucks:
        t = r["departure_time"]
        prev = I.dp
        for h in r["route"][1:-1]:
            arrival = t + I.tt(prev, h)
            t = max(arrival, I.open(h)) + I.service(h)
            print(f"  {h}: arrives {hhmm(arrival)}, unloaded at {hhmm(t)}")
            prev = h
        load = sum(r["delivered_to_ds"].values())
        print(f"  load {r['delivered_to_ds']} = {load} packages, truck capacity {I.cap_t}")

    # 3. vans: departure, load, time spent driving / serving / waiting, visiting order
    print("\nVans")
    count = {}
    not_in_order = 0
    for r in vans:
        hub = r["route"][0]
        customers = r["route"][1:-1]
        count[hub] = count.get(hub, 0) + 1
        t = r["departure_time"]
        prev = hub
        drive = 0
        service = 0
        waiting = 0
        for c in customers:
            arrival = t + I.tt(prev, c)
            drive = drive + I.tt(prev, c)
            start = max(arrival, I.open(c))
            waiting = waiting + start - arrival
            service = service + I.service(c)
            t = start + I.service(c)
            prev = c
        drive = drive + I.tt(prev, hub)
        shift = t + I.tt(prev, hub) - r["departure_time"]
        load = sum(I.demand(c) for c in customers)
        # is the given order feasible (with the best departure time)? is another order feasible?
        given_ok = s.schedule(hub, customers) is not None
        other_ok = any(s.schedule(hub, list(p)) is not None for p in itertools.permutations(customers))
        if not given_ok:
            not_in_order = not_in_order + 1
        windows = " ".join(f"{c}[{hhmm(I.open(c))}-{hhmm(I.close(c))}]" for c in customers)
        print(f"  {r['vehicle_id']:24} {hub} leaves {hhmm(r['departure_time'])}  load {load:2}/{I.cap_v}  "
              f"shift {shift:3} = drive {drive} + service {service} + waiting {waiting}  "
              f"order feasible: {given_ok}, another order feasible: {other_ok}")
        print(f"      {windows}")
    print(f"\n{not_in_order} of {len(vans)} van routes are infeasible in the given order")
    print(f"Van routes per hub: {count} (Group 1 allows at most {(len(vans) + 1) // 2})")

    # 4. coverage and hub choice
    served = [c for r in vans for c in r["route"][1:-1]]
    print(f"Customers served: {len(set(served))} of {len(I.customers)}, served twice: {len(served) - len(set(served))}")
    far = 0
    for r in vans:
        for c in r["route"][1:-1]:
            closest = min(I.hubs, key=lambda h: I.tt(h, c))
            if closest != r["route"][0]:
                far = far + 1
    print(f"Customers not served from their closest hub: {far}")


if __name__ == "__main__":
    main()
