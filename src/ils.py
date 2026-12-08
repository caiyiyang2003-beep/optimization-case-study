"""Iterated Local Search (ILS), built like the TSP lab (v2):

  1. initial solution   nearest neighbour + Group 1 repair (greedy_nn.py)
  2. local search       VND with two neighbourhoods, 2-opt (inside a route) then swap (between
                        two routes), best improvement. Chosen with src/tune_vnd.py, see
                        solutions/vnd_comparison.md: best mean cost over 5 seeds (stage C).
  3. perturbation       remove k random customers, put each back at its cheapest feasible place
  4. acceptance         keep the new solution if its cost < tolerance x best cost
  5. stop               time limit
  Then repeat 2-4 until the time is up, and return the best solution seen.

A solution is a list of van routes [hub, [customers]], as in greedy_nn.py. The truck routes are
computed from the van routes (greedy_nn.Solver.plan_trucks) whenever a total cost is needed;
every route gets its own vehicle. Local search only looks at the van cost (fast); acceptance
uses the total cost, vans + trucks (the objective Z of the maths model).

Every solution the ILS looks at is feasible: each changed route is checked with
Solver.schedule (capacity, time windows, shift length) and the Group 1 rules with
Solver.group1_ok, exactly as in the greedy.

Usage
  python3 src/ils.py -i data/instances/instance_03_medium_35pl.json -o solutions/03_medium_35pl_ils.json
"""
import argparse
import csv
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from instance_tools import load_instance  # noqa: E402
from greedy_nn import Infeasible, Solver, to_json  # noqa: E402


# ====================================================================== neighbourhoods
# A neighbourhood lists every small change of the current routes. A change is written as
# {route index: new list of customers}, e.g. {2: ["PL_5", "PL_1"]} = "route 2 becomes PL_5, PL_1".
# A change with an empty list closes that route.

class Neighbourhoods:
    def __init__(self, solver):
        self.s = solver

    def two_opt(self, routes):
        """Inside one route: reverse the part seq[i..j] (as in the TSP lab)."""
        changes = []
        for r in range(len(routes)):
            seq = routes[r][1]
            for i in range(len(seq) - 1):
                for j in range(i + 1, len(seq)):
                    new = seq[:i] + seq[i:j + 1][::-1] + seq[j + 1:]
                    changes.append({r: new})
        return changes

    def or_opt(self, routes):
        """Inside one route: move 1, 2 or 3 consecutive customers to another place."""
        changes = []
        for r in range(len(routes)):
            seq = routes[r][1]
            for k in (1, 2, 3):
                for i in range(len(seq) - k + 1):
                    part = seq[i:i + k]
                    rest = seq[:i] + seq[i + k:]
                    for p in range(len(rest) + 1):
                        if p != i:                        # p == i gives the same route
                            changes.append({r: rest[:p] + part + rest[p:]})
        return changes

    def relocate(self, routes):
        """Between two routes: move one customer into another route."""
        changes = []
        for r1 in range(len(routes)):
            s1 = routes[r1][1]
            for i in range(len(s1)):
                rest = s1[:i] + s1[i + 1:]
                for r2 in range(len(routes)):
                    if r2 == r1:
                        continue
                    s2 = routes[r2][1]
                    for p in range(len(s2) + 1):
                        changes.append({r1: rest, r2: s2[:p] + [s1[i]] + s2[p:]})
        return changes

    def swap(self, routes):
        """Between two routes: exchange two customers."""
        changes = []
        for r1 in range(len(routes)):
            s1 = routes[r1][1]
            for r2 in range(r1 + 1, len(routes)):
                s2 = routes[r2][1]
                for i in range(len(s1)):
                    for j in range(len(s2)):
                        new1 = s1[:i] + [s2[j]] + s1[i + 1:]
                        new2 = s2[:j] + [s1[i]] + s2[j + 1:]
                        changes.append({r1: new1, r2: new2})
        return changes

    def two_opt_star(self, routes):
        """Between two routes: exchange their ends (A1 + B2 and B1 + A2)."""
        changes = []
        for r1 in range(len(routes)):
            s1 = routes[r1][1]
            for r2 in range(r1 + 1, len(routes)):
                s2 = routes[r2][1]
                for i in range(len(s1) + 1):
                    for j in range(len(s2) + 1):
                        if (i, j) == (0, 0) or (i, j) == (len(s1), len(s2)):
                            continue                      # nothing would change
                        changes.append({r1: s1[:i] + s2[j:], r2: s2[:j] + s1[i:]})
        return changes


NEIGHBOURHOODS = ("two_opt", "or_opt", "relocate", "swap", "two_opt_star")


# ====================================================================== 2. local search: VND

class VND:
    """Variable Neighbourhood Descent: try the first neighbourhood; after an improvement go
    back to the first one, otherwise go on to the next one. Stop when none improves."""

    def __init__(self, solver, names=("two_opt", "swap"), strategy="best"):
        self.s = solver
        hoods = Neighbourhoods(solver)
        self.hoods = [getattr(hoods, n) for n in names]   # e.g. [hoods.two_opt, hoods.or_opt]
        self.strategy = strategy                          # "best" or "first" improvement

    def apply(self, routes, change):
        """The routes after `change` (a route left empty is removed)."""
        new = [list(x) for x in routes]
        for r in change:
            new[r][1] = change[r]
        return [x for x in new if len(x[1]) > 0]

    def delta(self, routes, change):
        """Van cost after the change - van cost before (only the changed routes)."""
        before = 0
        after = 0
        for r in change:
            hub = routes[r][0]
            before = before + self.s.route_cost(hub, routes[r][1])
            if len(change[r]) > 0:
                after = after + self.s.route_cost(hub, change[r])
        return after - before

    def feasible(self, routes, change, new_routes):
        """Every changed route is feasible, and the Group 1 rules still hold."""
        for r in change:
            if len(change[r]) > 0 and self.s.schedule(routes[r][0], change[r]) is None:
                return False
        return self.s.group1_ok(new_routes)

    def find_move(self, routes, changes):
        """The improving feasible change to make: the cheapest one ("best"), or the first one
        found ("first"). None if no change improves."""
        best = None                                       # (delta, new routes)
        for change in changes:
            d = self.delta(routes, change)
            if d >= 0:
                continue                                  # not an improvement
            if best is not None and d >= best[0]:
                continue                                  # not better than what we have
            new_routes = self.apply(routes, change)
            if not self.feasible(routes, change, new_routes):
                continue
            best = (d, new_routes)
            if self.strategy == "first":
                break
        return best

    def improve(self, routes, deadline=None):
        steps = 0
        k = 0                                             # current neighbourhood
        while k < len(self.hoods):
            if deadline is not None and time.time() >= deadline:
                break
            move = self.find_move(routes, self.hoods[k](routes))
            if move is not None:
                routes = move[1]
                steps = steps + 1
                k = 0                                     # back to the first neighbourhood
            else:
                k = k + 1
        return routes, steps


# ====================================================================== 3. perturbation

class RandomRemovalPerturbation:
    """Remove k random customers, then put them back one by one (in random order) at the
    cheapest feasible place: inside an existing route, or alone in a new van from the
    cheapest hub. Then repair the Group 1 rules (greedy_nn.repair_group1)."""

    def __init__(self, solver, rng, k):
        self.s = solver
        self.rng = rng
        self.k = k

    def perturb(self, routes):
        s = self.s
        removed = self.rng.sample(s.I.customers, min(self.k, len(s.I.customers)))

        # take them out (a route left empty is closed)
        new_routes = []
        for h, seq in routes:
            rest = [c for c in seq if c not in removed]
            if len(rest) > 0:
                new_routes.append([h, rest])
        routes = new_routes

        # put them back, cheapest place first
        self.rng.shuffle(removed)
        for c in removed:
            best = None                                   # (extra cost, route index or None, new seq / route)
            for r in range(len(routes)):
                h, seq = routes[r]
                old_cost = s.route_cost(h, seq)
                for p in range(len(seq) + 1):
                    new = seq[:p] + [c] + seq[p:]
                    extra = s.route_cost(h, new) - old_cost
                    if (best is None or extra < best[0]) and s.schedule(h, new) is not None:
                        best = (extra, r, new)
            for h in s.I.hubs:                            # or a new van just for c
                extra = s.route_cost(h, [c])
                if (best is None or extra < best[0]) and s.schedule(h, [c]) is not None:
                    best = (extra, None, [h, [c]])
            if best[1] is None:
                routes.append(best[2])
            else:
                routes[best[1]][1] = best[2]
        return s.repair_group1(routes)


# ====================================================================== 4. acceptance

class BestBasedThresholdAcceptance:
    """Accept a new solution if its cost is below tolerance x best cost (TSP lab v2).
    With 1.02 we also accept solutions up to 2 % worse than the best, so the search can leave
    a local optimum."""

    def __init__(self, tolerance=1.02):
        self.tolerance = tolerance

    def accept(self, cost, best_cost):
        return cost < self.tolerance * best_cost


# ====================================================================== the ILS loop

class ILS:
    def __init__(self, inst, time_limit=60.0, seed=0, neighbourhoods=("two_opt", "swap"),
                 strategy="best", k=None, tolerance=1.02, max_iterations=None):
        self.solver = Solver(inst)
        self.rng = random.Random(seed)             # same seed = same run (reproducible)
        self.time_limit = time_limit
        self.max_iterations = max_iterations       # optional, to compare runs exactly
        self.vnd = VND(self.solver, neighbourhoods, strategy)
        if k is None:
            k = max(2, round(0.1 * len(inst.customers)))   # remove 10 % of the customers
        self.perturbation = RandomRemovalPerturbation(self.solver, self.rng, k)
        self.acceptance = BestBasedThresholdAcceptance(tolerance)
        self.log = []                              # one line per iteration, saved as a CSV

    def evaluate(self, routes):
        """Total cost (vans + trucks) and the full plan (trucks, vans).
        (inf, None) if no truck plan works for these van routes."""
        s = self.solver
        vans = []
        for h, seq in routes:
            vans.append((h, s.schedule(h, seq)))
        try:
            trips = s.plan_trucks(vans)
        except Infeasible:
            return float("inf"), None
        cost = s.total_cost(routes)
        for t in trips:
            cost = cost + t["cost"]
        return cost, (trips, vans)

    def solve(self):
        start = time.time()
        deadline = start + self.time_limit

        # 1. initial solution, improved once by the local search
        current = self.solver.repair_group1(self.solver.nearest_neighbor())
        current, _ = self.vnd.improve(current, deadline)
        cur_cost, plan = self.evaluate(current)
        best_cost, best_plan = cur_cost, plan            # best solution seen so far

        it = 0
        while time.time() < deadline:
            if self.max_iterations is not None and it >= self.max_iterations:
                break
            it = it + 1
            # 3. perturbation, then 2. local search
            try:
                cand = self.perturbation.perturb(current)
            except Infeasible:                     # Group 1 repair failed: skip this iteration
                continue
            cand, steps = self.vnd.improve(cand, deadline)
            cost, plan = self.evaluate(cand)
            # 4. acceptance
            accepted = self.acceptance.accept(cost, best_cost)
            if accepted:
                current, cur_cost = cand, cost
                if cost < best_cost:
                    best_cost, best_plan = cost, plan
            self.log.append((it, round(time.time() - start, 2), cur_cost, cost, best_cost, int(accepted), steps))
        return best_cost, best_plan, it


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--instance", "-i", required=True)
    ap.add_argument("--out", "-o", required=True)
    ap.add_argument("--time-limit", type=float, default=60.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--neighbourhoods", nargs=2, choices=NEIGHBOURHOODS, default=["two_opt", "swap"])
    ap.add_argument("--strategy", choices=("first", "best"), default="best")
    args = ap.parse_args()

    inst = load_instance(args.instance)
    ils = ILS(inst, args.time_limit, args.seed, args.neighbourhoods, args.strategy)
    cost, plan, iterations = ils.solve()
    if plan is None:
        sys.exit("No feasible solution found")
    sol = to_json(inst, *plan)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(sol, f, indent=2)
    with open(os.path.splitext(args.out)[0] + "_progress.csv", "w", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["iter", "elapsed", "current", "candidate", "best", "accepted", "vnd_steps"])
        w.writerows(ils.log)
    print(f"{inst.name}: best {cost / 100:.2f} EUR after {iterations} iterations -> {args.out}")


if __name__ == "__main__":
    main()
