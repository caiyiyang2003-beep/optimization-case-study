"""Business indicators of our plans, for Titan Freight (the "company" view of the report).

For every instance it reads the ILS plan (solutions/*_ils.json), the greedy plan and the ILS
summary, and computes what a logistics manager looks at:
  - can the plan be run as it is?   validator violations, customers on time
  - what does a day cost?           total cost, cost per delivery, share of fixed cost
  - what does it save?              against the greedy plan, with the best and with the WORST seed
  - how many vehicles?              truck and van routes, how full they are
  - how fragile is it?              time margin before each window closes, and the customers
                                    still on time if every van leg takes 20 % longer
On the medium instance the same indicators are computed for the legacy plan.

  python3 src/business_metrics.py      -> solutions/business_metrics.md
Run src/run_ils_all.py first (and src/price_of_rules.py for the last table).
"""
import copy
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from evaluate_solution import evaluate_solution  # noqa: E402
from greedy_nn import Solver  # noqa: E402
from instance_tools import load_instance  # noqa: E402
from make_figures import INSTANCES, ils_summary, instance_path  # noqa: E402

ROOT = os.path.join(HERE, "..")
SOL = os.path.join(ROOT, "solutions")
LEGACY = os.path.join(ROOT, "data", "medium_35pl", "solution_legacy_medium_35pl.json")
SLOWER = 1.20        # stress test: every van leg takes 20 % longer
MARGIN = 30          # a customer is "safe" if the van arrives at least 30 min before the window closes


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def late_if_slower(I, hub, customers, departure, factor):
    """Customers that would be late if every leg of this van route took `factor` times longer,
    with the van leaving at the planned time."""
    late = 0
    t = departure
    prev = hub
    for c in customers:
        arrival = t + math.ceil(I.tt(prev, c) * factor)
        if arrival > I.close(c):
            late = late + 1
        t = max(arrival, I.open(c)) + I.service(c)
        prev = c
    return late


def plan_indicators(I, raw, sol):
    """Indicators of one plan in our format ("stops" with arrival and departure)."""
    res = evaluate_solution(raw, sol)
    solver = Solver(I)
    trucks, vans = 0, 0
    slack, fill, shift = [], [], []
    late, late_before, slack_before, hours, hours_before = 0, 0, [], 0, 0
    for r in sol["routes"]:
        stops = r["stops"]
        if stops[0]["node"] == I.dp:
            trucks = trucks + 1
            continue
        vans = vans + 1
        hub = stops[0]["node"]
        customers = [s["node"] for s in stops[1:-1]]
        for s in stops[1:-1]:
            slack.append(I.close(s["node"]) - s["arrival"])
        fill.append(sum(I.nodes[c]["demand"] for c in customers) / I.cap_v)
        shift.append((stops[-1]["arrival"] - stops[0]["departure"]) / I.dmax_v)
        late = late + late_if_slower(I, hub, customers, stops[0]["departure"], SLOWER)
        hours = hours + (stops[-1]["arrival"] - stops[0]["departure"]) / 60
        # the same route with the departure of the solver (as late as possible, before retime.py)
        latest = solver.schedule(hub, customers)
        late_before = late_before + late_if_slower(I, hub, customers, latest[0][2], SLOWER)
        hours_before = hours_before + (latest[-1][1] - latest[0][2]) / 60
        for c, arrival, _ in latest[1:-1]:
            slack_before.append(I.close(c) - arrival)
    n = len(I.customers)
    demand = sum(I.nodes[c]["demand"] for c in I.customers)
    cost = res["calculatedCostCents"] / 100
    return {
        "valid": res["isValid"], "violations": len(res["violations"]),
        "cost": cost, "per_delivery": cost / n, "per_package": cost / demand,
        "fixed_share": (trucks * I.fixed_t + vans * I.fixed_v) / res["calculatedCostCents"],
        "km": res["totalDistanceKm"], "drive_h": res["totalTravelTimeMin"] / 60,
        "trucks": trucks, "vans": vans,
        "safe_before": sum(1 for s in slack_before if s >= MARGIN) / n,
        "on_time_slower_before": (n - late_before) / n,
        "van_hours": hours, "extra_wait_h": hours - hours_before,
        "van_fill": sum(fill) / len(fill), "truck_fill": demand / (trucks * I.cap_t),
        "shift": sum(shift) / len(shift),
        "on_time": sum(1 for s in slack if s >= 0) / n, "min_slack": min(slack),
        "safe": sum(1 for s in slack if s >= MARGIN) / n, "on_time_slower": (n - late) / n,
    }


def legacy_indicators(I, raw):
    """The same indicators for the legacy plan (old format: "route" + one "departure_time"),
    priced with the official cost method V2."""
    legacy = read_json(LEGACY)
    v2 = copy.deepcopy(legacy)
    v2["version"] = "2"
    res = evaluate_solution(raw, v2)
    trucks = [r for r in legacy["routes"] if r["route"][0] == I.dp]
    vans = [r for r in legacy["routes"] if r["route"][0] != I.dp]
    late, before_stock, too_long, slack, fill = 0, 0, 0, [], []
    ready = {}                                   # when each hub has been unloaded by the truck
    for r in trucks:
        t, prev = r["departure_time"], I.dp
        for h in r["route"][1:-1]:
            t = max(t + I.tt(prev, h), I.open(h)) + I.service(h)
            ready[h] = t
            prev = h
    for r in vans:
        hub, customers = r["route"][0], r["route"][1:-1]
        t = r["departure_time"]
        if t < ready.get(hub, 0):
            before_stock = before_stock + 1
        start, prev = t, hub
        for c in customers:
            arrival = t + I.tt(prev, c)
            slack.append(I.close(c) - arrival)
            if arrival > I.close(c):
                late = late + 1
            t = max(arrival, I.open(c)) + I.service(c)
            prev = c
        if t + I.tt(prev, hub) - start > I.dmax_v:
            too_long = too_long + 1
        fill.append(sum(I.nodes[c]["demand"] for c in customers) / I.cap_v)
    n = len(I.customers)
    demand = sum(I.nodes[c]["demand"] for c in I.customers)
    cost = res["calculatedCostCents"] / 100
    return {
        "valid": res["isValid"], "violations": len(res["violations"]) + 1,   # + truck overload
        "cost": cost, "per_delivery": cost / n, "per_package": cost / demand,
        "fixed_share": (len(trucks) * I.fixed_t + len(vans) * I.fixed_v) / res["calculatedCostCents"],
        "km": res["totalDistanceKm"], "drive_h": res["totalTravelTimeMin"] / 60,
        "trucks": len(trucks), "vans": len(vans),
        "van_fill": sum(fill) / len(fill), "truck_fill": demand / (len(trucks) * I.cap_t),
        "on_time": sum(1 for s in slack if s >= 0) / n, "min_slack": min(slack),
        "safe": sum(1 for s in slack if s >= MARGIN) / n,
        "before_stock": before_stock, "too_long": too_long,
    }


def pct(x):
    return f"{100 * x:.0f} %"


def eur(x):
    return f"{x:,.2f}".replace(",", " ")


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(lines)


def main():
    summary = ils_summary()
    out = ["# Business indicators (Titan Freight)", "",
           "Written by src/business_metrics.py. Cost method V2. Instances marked * are our cleaned versions.", ""]

    # 1. legacy against our plans, medium instance
    path = instance_path("03_medium_35pl", "instances")
    I, raw = load_instance(path), read_json(path)
    leg = legacy_indicators(I, raw)
    gre = plan_indicators(I, raw, read_json(os.path.join(SOL, "03_medium_35pl_greedy.json")))
    ils = plan_indicators(I, raw, read_json(os.path.join(SOL, "03_medium_35pl_ils.json")))
    rows = [
        ["Violations (validator, + truck overload for legacy)", leg["violations"], gre["violations"], ils["violations"]],
        ["Customers served on time", pct(leg["on_time"]), pct(gre["on_time"]), pct(ils["on_time"])],
        ["Customers with >= 30 min margin", pct(leg["safe"]), pct(gre["safe"]), pct(ils["safe"])],
        ["Vans leaving before their goods arrive", leg["before_stock"], 0, 0],
        ["Van shifts over 8 h", leg["too_long"], 0, 0],
        ["Truck load / capacity", pct(leg["truck_fill"]), pct(gre["truck_fill"]), pct(ils["truck_fill"])],
        ["Daily cost (EUR)", eur(leg["cost"]), eur(gre["cost"]), eur(ils["cost"])],
        ["Cost per delivery (EUR)", eur(leg["per_delivery"]), eur(gre["per_delivery"]), eur(ils["per_delivery"])],
        ["Truck / van routes", f"{leg['trucks']} / {leg['vans']}", f"{gre['trucks']} / {gre['vans']}",
         f"{ils['trucks']} / {ils['vans']}"],
        ["Kilometres", leg["km"], gre["km"], ils["km"]],
        ["Driving hours", f"{leg['drive_h']:.1f}", f"{gre['drive_h']:.1f}", f"{ils['drive_h']:.1f}"],
    ]
    out += ["## 1. Legacy plan against our plans (03 medium, 35 customers)", "",
            table(["Indicator", "Legacy", "Greedy", "ILS"], rows), ""]

    # 2. every instance: (a) cost, (b) reliability
    cost_rows, rel_rows = [], []
    tot = {"greedy": 0, "best": 0, "worst": 0, "n": 0, "wait": 0, "late_b": 0, "late_a": 0}
    for name, label, folder in INSTANCES:
        p = instance_path(name, folder)
        I, raw = load_instance(p), read_json(p)
        k = plan_indicators(I, raw, read_json(os.path.join(SOL, f"{name}_ils.json")))
        greedy = read_json(os.path.join(SOL, f"{name}_greedy.json"))["claimed_cost_cents"] / 100
        mean, best, worst = summary[name]
        n = len(I.customers)
        tot["greedy"] += greedy
        tot["best"] += best
        tot["worst"] += worst
        tot["n"] += n
        tot["wait"] += k["extra_wait_h"]
        tot["late_b"] += round(n * (1 - k["on_time_slower_before"]))
        tot["late_a"] += round(n * (1 - k["on_time_slower"]))
        cost_rows.append([label, n, "0" if k["valid"] else k["violations"], eur(greedy), eur(best), eur(worst),
                          pct(1 - best / greedy), pct(1 - worst / greedy), eur(k["per_delivery"]),
                          f"{k['trucks']} / {k['vans']}", pct(k["fixed_share"]), pct(k["van_fill"]),
                          pct(k["truck_fill"])])
        rel_rows.append([label, pct(k["safe_before"]), pct(k["safe"]), pct(k["on_time_slower_before"]),
                         pct(k["on_time_slower"]), f"{k['min_slack']:.0f}", f"{k['extra_wait_h']:.1f}"])
    out += ["## 2. Cost of our plans on every instance", "",
            "Greedy and ILS daily cost; ILS best and worst of 5 seeds (60 s each). Saved = 1 - ILS / greedy: "
            "the worst seed is the saving the company gets even with the least lucky run. EUR / delivery "
            "and the vehicle columns are for the best ILS plan.", "",
            table(["Instance", "Customers", "Violations", "Greedy (EUR)", "ILS best (EUR)", "ILS worst (EUR)",
                   "Saved (best)", "Saved (worst)", "EUR / delivery", "Trucks / vans", "Fixed-cost share",
                   "Van fill", "Truck fill"], cost_rows), "",
            f"All 10 instances together ({tot['n']} customers): greedy {eur(tot['greedy'])} EUR per day, "
            f"ILS {eur(tot['best'])} EUR (best seed), {eur(tot['worst'])} EUR (worst seed): "
            f"{pct(1 - tot['best'] / tot['greedy'])} and {pct(1 - tot['worst'] / tot['greedy'])} saved.", "",
            "## 3. Reliability: robust timing (src/retime.py)", "",
            "Before = every van leaves as late as possible (the solver's schedule). After = departures moved "
            "up to 30 min earlier by retime.py; same routes, same cost. Stress test: every van leg takes "
            "20 % longer and vans leave at the planned time (truck delays are not simulated). Extra waiting "
            "= driver hours added by the earlier departures (not charged in the cost model).", "",
            table(["Instance", ">= 30 min margin, before", ">= 30 min margin, after",
                   "On time at +20 %, before", "On time at +20 %, after", "Min margin after (min)",
                   "Extra waiting (h)"], rel_rows), "",
            f"All instances: customers late at +20 % travel time: {tot['late_b']} of {tot['n']} before, "
            f"{tot['late_a']} after; {tot['wait']:.1f} driver hours of waiting added in total.", ""]

    # 3. price of the Group 1 rules (if the experiment has been run)
    rules = os.path.join(SOL, "price_of_rules.csv")
    if os.path.exists(rules):
        labels = {name: label for name, label, _ in INSTANCES}
        rows = []
        with open(rules, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter=";"):
                with_rules = summary[r["instance"]][1]
                without = int(r["best_cents_without_rules"]) / 100
                rows.append([labels[r["instance"]], eur(with_rules), eur(without), eur(with_rules - without),
                             pct((with_rules - without) / with_rules), f"{r['trucks']} / {r['vans']}"])
        out += ["## 4. What the Group 1 hub rules cost per day", "",
                "Same ILS (5 seeds x 60 s, best run) with and without the two Group 1 rules (>= 2 van "
                "routes per hub, <= ceil(t/2) per hub). Plans without the rules are not valid "
                "submissions; they only measure the price of the agreement. A negative price means the "
                "search did better with the rules (the 60 s search is not exact).", "",
                table(["Instance", "With rules (EUR)", "Without rules (EUR)", "Price per day (EUR)", "Price (%)",
                       "Trucks / vans without rules"], rows), ""]

    with open(os.path.join(SOL, "business_metrics.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
