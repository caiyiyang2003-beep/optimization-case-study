# Greedy solver (nearest neighbour) for the two-echelon problem.
#
# Steps (each step is one part of this file):
#   1. vans:   nearest neighbour, one van route after the other
#   2. Group 1 rules: at least 2 van routes per hub, at most ceil(t/2) per hub
#   3. trucks: nearest neighbour from the DP to the hubs
#   4. stock check at every hub (a van may only take goods a truck already unloaded)
#   5. write the solution in the format of the course
#
# The numbers like (19) or (26) in the comments are the constraint numbers of our maths model
# (Google Doc, tab "maths model", or math_model.md).
#
# Notation used everywhere:
#   I        the instance (see instance_tools.py): I.tt(a, b) = driving time from a to b,
#            I.open(a) / I.close(a) = time window, I.service(a) = service time, ...
#   seq      the customers of one van route, in visiting order, e.g. ["PL_3", "PL_7"]
#   [hub, seq]   one van route: it leaves `hub`, visits `seq`, comes back to `hub`
#   stops    the schedule of a route: a list of (node, arrival time, departure time)

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instance_tools import InstanceError, load_instance  # noqa: E402

# ====================================================================== choose here
# 01_toy_2pl, 02_small_easy_8pl, 03_medium_35pl, 04_district_50pl, 06_micro_hubs_18ds,
# 10_metropolis_75pl, and our cleaned instances: 05_suburban_52pl_clean, 07_regional_58pl_clean,
# 08_legacy_crm_60pl_clean, 09_urban_64pl_clean
INSTANCE = "03_medium_35pl"


class Infeasible(Exception):
    """Raised when the instance cannot be solved (the message says why)."""
    pass


class Solver:
    def __init__(self, inst):
        self.I = inst
        # the evaluator only checks the Group 1 rules when there is more than one hub
        self.group1 = len(inst.hubs) > 1

        # Earliest time each hub can have stock: a truck leaves the DP when it opens, drives
        # straight to the hub and unloads. No van can leave a hub before that (33).
        self.ready = {}
        for h in inst.hubs:
            arrival = inst.open(inst.dp) + inst.tt(inst.dp, h)
            start = max(arrival, inst.open(h))            # wait if the hub is not open yet
            self.ready[h] = start + inst.service(h)

    # ================================================================== one van route

    def load_ok(self, seq):
        """Van capacity, with pickups (19), (22).
        The van leaves with all its deliveries; at each customer it drops the delivery and
        takes the pickup, so the load must stay <= capacity after every stop."""
        I = self.I
        load = 0
        for c in seq:
            load = load + I.demand(c)
        if load > I.cap_v:
            return False
        for c in seq:
            load = load - I.demand(c) + I.pickup(c)
            if load > I.cap_v:
                return False
        return True

    def latest_departure(self, hub, seq):
        """Latest time the van can leave `hub` and still arrive at every customer before its
        window closes (26) and be back at the hub before it closes (27).
        We go backwards, from the last customer to the first."""
        I = self.I
        latest = I.close(hub)            # latest arrival back at the hub
        nxt = hub                        # the node after the current customer
        for c in reversed(seq):
            # to reach `nxt` in time, we must arrive at c at the latest at:
            from_c = latest - I.tt(c, nxt) - I.service(c)
            latest = min(I.close(c), from_c)
            nxt = c
        return latest - I.tt(hub, nxt)   # leave the hub this long before the first customer

    def simulate(self, hub, seq, dep):
        """Drive the route: leave `hub` at time `dep`, visit `seq`, come back to `hub`.
        Returns the stops [(node, arrival, departure), ...], or None if a time window fails.
        Used for van routes (hub = DS) and for truck routes (hub = DP).
          - arriving after the window closes is not allowed (26), (10)
          - arriving early is allowed, the vehicle waits until the window opens (26)
          - service may end after the window closes (instructor's reply)"""
        I = self.I
        t = dep
        prev = hub
        stops = [(hub, dep, dep)]
        for c in seq:
            arrival = t + I.tt(prev, c)                   # (23), (24), (7), (8)
            if arrival > I.close(c):
                return None
            start = max(arrival, I.open(c))               # wait if too early
            t = start + I.service(c)                      # time we leave c
            stops.append((c, arrival, t))
            prev = c
        back = t + I.tt(prev, hub)                        # (25), (9)
        if back > I.close(hub):                           # (27), (6)
            return None
        stops.append((hub, back, back))
        return stops

    def schedule(self, hub, seq):
        """Schedule of the van route [hub, seq], or None if the route is not feasible.
        The van leaves as late as possible (so it never waits for nothing), but not before
        the hub is open (27) and not before a truck can have brought stock (33)."""
        I = self.I
        if len(seq) == 0 or not self.load_ok(seq):
            return None
        dep = min(self.latest_departure(hub, seq), I.close(hub))
        if dep < self.ready[hub] or dep < I.open(hub):
            return None
        stops = self.simulate(hub, seq, dep)
        if stops is None:
            return None
        back = stops[-1][1]
        if back - dep > I.dmax_v:                         # max van shift (28)
            return None
        return stops

    def route_cost(self, hub, seq):
        """Cost of one van route: fixed cost + driving minutes x cost per minute (objective)."""
        minutes = self.I.path_min([hub] + seq + [hub])
        return self.I.fixed_v + self.I.min_v * minutes

    def total_cost(self, routes):
        """Cost of all van routes."""
        cost = 0
        for hub, seq in routes:
            cost = cost + self.route_cost(hub, seq)
        return cost

    # ================================================================== 1. nearest neighbour (vans)

    def nearest_neighbor(self):
        """Builds the van routes one after the other. Every customer ends up in exactly one
        route (16), and every route is feasible (schedule is not None)."""
        I = self.I
        todo = list(I.customers)          # customers without a van yet
        routes = []
        while len(todo) > 0:
            # A new van starts at the (hub, customer) pair with the shortest driving time.
            # min() compares the tuples on the first value (the time) first.
            pairs = []
            for h in I.hubs:
                for c in todo:
                    if self.schedule(h, [c]) is not None:
                        pairs.append((I.tt(h, c), h, c))
            if len(pairs) == 0:
                raise Infeasible(f"customers {todo} cannot be served even by a dedicated van")
            _, hub, c = min(pairs)
            seq = [c]
            todo.remove(c)

            # Then it keeps driving to the closest customer that still fits in the route.
            while True:
                candidates = []
                for c in todo:
                    if self.schedule(hub, seq + [c]) is not None:
                        candidates.append((I.tt(seq[-1], c), c))
                if len(candidates) == 0:
                    break                 # nothing fits any more: this van goes back
                _, c = min(candidates)
                seq.append(c)
                todo.remove(c)
            routes.append([hub, seq])
        return routes

    # ================================================================== 2. Group 1 rules

    def count_per_hub(self, routes):
        """Number of van routes leaving each hub, e.g. {"DS_1": 5, "DS_2": 3, "DS_3": 4}."""
        count = {}
        for g in self.I.hubs:
            count[g] = 0
        for h, seq in routes:
            count[h] = count[h] + 1
        return count

    def group1_ok(self, routes):
        """At least 2 van routes per hub (36) and at most ceil(t/2) of the t van routes (37).
        2k <= t + 1 is the same as k <= ceil(t/2)."""
        if not self.group1:
            return True
        t = len(routes)
        for k in self.count_per_hub(routes).values():
            if k < 2 or 2 * k > t + 1:
                return False
        return True

    @staticmethod
    def violation(count, t):
        """How far we are from the Group 1 rules (0 = both rules hold).
        A missing van counts double, so opening a van at a hub with too few is always progress."""
        v = 0
        for k in count.values():
            v = v + 2 * max(0, 2 - k)               # missing vans (36)
            v = v + max(0, 2 * k - t - 1)           # too many vans (37)
        return v

    def repair_group1(self, routes):
        """While a rule is broken: take one customer out of a route and give it its own van,
        from a hub that needs one more van. Among all such moves, choose the cheapest.
        Only the changed route and the new van are costed, the other routes do not change."""
        routes = [list(r) for r in routes]        # copy, so we do not change the caller's list
        while not self.group1_ok(routes):
            count = self.count_per_hub(routes)
            v0 = self.violation(count, len(routes))

            # hubs where one more van makes the violation smaller
            useful = []
            for g in self.I.hubs:
                count[g] = count[g] + 1
                if self.violation(count, len(routes) + 1) < v0:
                    useful.append(g)
                count[g] = count[g] - 1

            best = None                           # (extra cost, route index, rest, new hub, customer)
            for r in range(len(routes)):
                h, seq = routes[r]
                if len(seq) < 2:                  # a route must keep at least one customer
                    continue
                for i in range(len(seq)):
                    c = seq[i]
                    rest = seq[:i] + seq[i + 1:]  # the route without c
                    if self.schedule(h, rest) is None:
                        continue
                    saved = self.route_cost(h, seq) - self.route_cost(h, rest)
                    for g in useful:
                        if self.schedule(g, [c]) is not None:
                            extra = self.route_cost(g, [c]) - saved
                            if best is None or extra < best[0]:
                                best = (extra, r, rest, g, c)
            if best is None:
                raise Infeasible("Group 1 rules cannot be met")
            _, r, rest, g, c = best
            routes[r][1] = rest
            routes.append([g, [c]])
        return routes

    # ================================================================== 3. trucks

    def truck_trip(self, order):
        """One truck route DP -> hubs in `order` -> DP, or None if a time window (6), (10) or
        the max truck shift (11) fails. A truck visits each hub at most once (3)."""
        I = self.I
        # leave the DP so that the truck arrives when the first hub opens (no waiting)
        dep = max(I.open(I.dp), I.open(order[0]) - I.tt(I.dp, order[0]))
        stops = self.simulate(I.dp, order, dep)
        if stops is None:
            return None
        back = stops[-1][1]
        if back - dep > I.dmax_t:
            return None
        minutes = I.path_min([I.dp] + list(order) + [I.dp])
        return {"hubs": list(order),
                "dep": dep,
                "visits": stops[1:-1],          # (hub, arrival, end of unloading)
                "ret": back,
                "cost": I.fixed_t + I.min_t * minutes}

    def direct_trip(self, h, load):
        """A truck that goes only to hub h and unloads `load` packages there."""
        trip = self.truck_trip([h])
        if trip is None:
            raise Infeasible(f"no truck can reach {h} in its time window")
        trip["unload"] = {h: load}
        return trip

    def nearest_trucks(self, todo):
        """Nearest neighbour for the trucks. todo = {hub: packages still to bring}.
        From the DP, the truck goes to the closest hub whose packages still fit in the truck (4)
        and whose window can still be met; when no hub fits, it goes back to the DP."""
        I = self.I
        todo = dict(todo)                          # copy
        trips = []
        while len(todo) > 0:
            order = []                             # hubs of this truck, in visiting order
            unload = {}                            # packages unloaded at each of them (q_ts)
            while True:
                if len(order) == 0:
                    last = I.dp
                else:
                    last = order[-1]
                loaded = sum(unload.values())
                candidates = []
                for h in todo:
                    if loaded + todo[h] <= I.cap_t and self.truck_trip(order + [h]) is not None:
                        candidates.append((I.tt(last, h), h))
                if len(candidates) == 0:
                    break
                _, h = min(candidates)
                order.append(h)
                unload[h] = todo.pop(h)
            if len(order) == 0:
                raise Infeasible(f"no truck can reach {sorted(todo)} in their time windows")
            trip = self.truck_trip(order)
            trip["unload"] = unload
            trips.append(trip)
        return trips

    def plan_trucks(self, vans):
        """All truck routes for the given van routes (vans = [(hub, stops), ...]).
        1. how many packages each hub needs = deliveries of its vans (29), (31)
        2. demand above a full truckload: full direct trucks first (4)
        3. the rest by nearest neighbour (nearest_trucks)
        4. stock check (step 4): a hub that runs short gets its own direct truck, and we
           plan again."""
        I = self.I
        need = {}
        for h in I.hubs:
            need[h] = 0
        for h, stops in vans:
            for c, arrival, departure in stops[1:-1]:
                need[h] = need[h] + I.demand(c)

        full = []                                  # full direct trucks
        todo = {}                                  # what is left for the nearest neighbour
        for h in I.hubs:
            d = need[h]
            while d > I.cap_t:
                full.append(self.direct_trip(h, I.cap_t))
                d = d - I.cap_t
            if d > 0:
                todo[h] = d

        alone = []                                 # hubs that get their own truck
        while True:
            trips = list(full)
            for h in alone:
                trips.append(self.direct_trip(h, todo[h]))
            others = {}
            for h in todo:
                if h not in alone:
                    others[h] = todo[h]
            trips = trips + self.nearest_trucks(others)

            short = self.short_hubs(trips, vans)
            if len(short) == 0:
                return trips
            new = [h for h in short if h not in alone]
            if len(new) == 0:                      # already alone and still short
                raise Infeasible(f"not enough stock at {sorted(short)} when the vans leave")
            alone = alone + new

    # ================================================================== 4. stock check

    def short_hubs(self, trips, vans):
        """Hubs where a van would leave before the trucks have unloaded enough goods (29)-(33).
        Hub by hub: each time a van leaves, the packages unloaded so far must cover the packages
        taken by all the vans gone so far (hubs start empty, C1)."""
        I = self.I
        short = []
        for h in I.hubs:
            # truck unloads at h: (time unloading ends, packages)
            unloaded = []
            for trip in trips:
                for g, arrival, end in trip["visits"]:
                    if g == h:
                        unloaded.append((end, trip["unload"][h]))
            # van departures from h: (departure time, packages taken), earliest first
            departures = []
            for g, stops in vans:
                if g == h:
                    load = 0
                    for c, arrival, departure in stops[1:-1]:
                        load = load + I.demand(c)
                    departures.append((stops[0][2], load))
            departures.sort()

            taken = 0
            for dep, load in departures:
                taken = taken + load
                available = 0
                for end, q in unloaded:
                    if end <= dep:
                        available = available + q
                if taken > available:
                    short.append(h)
                    break
        return short

    # ================================================================== all steps

    def solve(self):
        routes = self.nearest_neighbor()                           # step 1
        routes = self.repair_group1(routes)                        # step 2
        vans = []
        for h, seq in routes:
            vans.append((h, self.schedule(h, seq)))
        trips = self.plan_trucks(vans)                             # steps 3 and 4
        return trips, vans


# ====================================================================== 5. output

def to_json(inst, trips, vans, team="team1", key="sk-most-2026-titan-g1"):
    """The solution in the format of the course, one vehicle per route (max_available is only
    indicative). The cost is computed as the validator does with "version": "2":
    fixed cost per route + driving minutes (duration matrix) x cost per minute."""
    routes = []
    cost = 0
    k = 0
    for t in trips:
        k = k + 1
        stops = [(inst.dp, t["dep"], t["dep"])] + t["visits"] + [(inst.dp, t["ret"], t["ret"])]
        routes.append({"vehicle_id": f"Heavy_Truck_{k}", "stops": stops_json(stops)})
        cost = cost + inst.fixed_t + inst.min_t * inst.path_min([s[0] for s in stops])
    k = 0
    for hub, stops in vans:
        k = k + 1
        routes.append({"vehicle_id": f"Delivery_Van_{k}", "stops": stops_json(stops)})
        cost = cost + inst.fixed_v + inst.min_v * inst.path_min([s[0] for s in stops])
    return {"team_name": team, "api_key": key, "instance_id": inst.name, "version": "2",
            "claimed_cost_cents": cost, "routes": routes}


def stops_json(stops):
    out = []
    for node, arrival, departure in stops:
        out.append({"node": node, "arrival": arrival, "departure": departure})
    return out


def solve_file(path, out):
    """Solve one instance file, write the solution and return a short summary."""
    inst = load_instance(path)
    trips, vans = Solver(inst).solve()
    sol = to_json(inst, trips, vans)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(sol, f, indent=2)
    return {"instance": inst, "solution": sol, "truck_trips": len(trips), "van_trips": len(vans)}


def main():
    sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
    from evaluate_solution import evaluate_solution
    folder = "cleaned" if INSTANCE.endswith("_clean") else "instances"
    path = os.path.join(HERE, "..", "data", folder, f"instance_{INSTANCE}.json")
    out = os.path.join(HERE, "..", "solutions", f"{INSTANCE}_greedy.json")
    try:
        r = solve_file(path, out)
    except InstanceError as e:
        sys.exit(f"Invalid instance: {e}")
    except Infeasible as e:
        sys.exit(f"No feasible solution: {e}")
    print(f"{r['instance'].name}: {r['truck_trips']} truck routes, {r['van_trips']} van routes, "
          f"cost {r['solution']['claimed_cost_cents'] / 100:.2f} EUR -> solutions/{INSTANCE}_greedy.json")
    with open(path, encoding="utf-8") as f:
        res = evaluate_solution(json.load(f), r["solution"])
    if res["isValid"]:
        print("Validator: OK")
    else:
        print("Validator: NOT VALID")
        for v in res["violations"]:
            print("  ", v)


if __name__ == "__main__":
    main()
