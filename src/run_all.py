import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from instance_tools import InstanceError, load_instance, simple_lower_bound  # noqa: E402
from evaluate_solution import evaluate_solution  # noqa: E402
from greedy_nn import Infeasible, solve_file  # noqa: E402

INSTANCES = os.path.join(HERE, "..", "data", "instances")
CLEANED = os.path.join(HERE, "..", "data", "cleaned")      # our cleaned 05, 07, 08, 09
OUT = os.path.join(HERE, "..", "solutions")


def run_one(path):
    name = os.path.basename(path).replace("instance_", "").replace(".json", "")
    try:
        inst = load_instance(path)
    except InstanceError as e:
        return [name, "invalid instance", "", "", "", "", "", str(e)]
    out = os.path.join(OUT, f"{name}_greedy.json")
    try:
        r = solve_file(path, out)
    except Infeasible as e:
        return [name, "infeasible", "", "", "", "", "", str(e)]
    with open(path, encoding="utf-8") as f:
        res = evaluate_solution(json.load(f), r["solution"])
    lb = simple_lower_bound(inst, 2 if len(inst.hubs) > 1 else 0)
    return [name, "solved", r["truck_trips"], r["van_trips"],
            f"{res['calculatedCostEur']:.2f}", f"{lb / 100:.2f}", "OK" if res["isValid"] else "NO",
            "; ".join(res["violations"][:2])]


def main():
    head = ["Instance", "Status", "Truck routes", "Van routes", "Cost (EUR)",
            "Lower bound (EUR)", "Validator", "Note"]
    paths = sorted(glob.glob(os.path.join(INSTANCES, "*.json"))) + sorted(glob.glob(os.path.join(CLEANED, "*.json")))
    rows = [run_one(p) for p in paths]
    table = "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                      ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])
    print(table)
    with open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8") as f:
        f.write("# Initial solutions (nearest neighbour)\n\n" + table + "\n")


if __name__ == "__main__":
    main()
