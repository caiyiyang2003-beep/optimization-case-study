# Reading an instance file, checking it, and a simple lower bound.
#
# All the data of the maths model ("Parameters" section) comes from here:
#   d_i = demand, p_i = pickup, s_i = service time, [a_i, b_i] = time window,
#   tau_ij = driving time (duration matrix), Q^T / Q^V = capacities, F^T / F^V = fixed costs,
#   c^T / c^V = cost per minute, D^T / D^V = max shift.
# Costs are kept in cents, as in the validator (no rounding problems with euros).

import json
import math
import os


class InstanceError(Exception):
    """Raised when the instance file is broken (the message says what is wrong)."""
    pass


class Instance:
    """All the data of one instance. load_instance() fills in these attributes:
      name        instance name (written in the solution file)
      nodes       {node id: node dict from the JSON}
      dp          id of the main depot (DP)
      hubs        ids of the hubs (DS)
      customers   ids of the customers (PL)
      durations   duration matrix {from: {to: minutes}}
      cap_t, cap_v       truck / van capacity (packages)            Q^T, Q^V
      fixed_t, fixed_v   fixed cost per truck / van route (cents)   F^T, F^V
      min_t, min_v       cost per minute of driving (cents)         c^T, c^V
      dmax_t, dmax_v     max truck / van shift (minutes)            D^T, D^V
    """

    def dist(self, u, v):
        """Euclidean distance rounded to whole km, as in evaluate_solution.py."""
        a = self.nodes[u]
        b = self.nodes[v]
        return round(math.hypot(a["x"] - b["x"], a["y"] - b["y"]))

    def tt(self, u, v):
        """Driving time from u to v (tau_uv), from the duration matrix. If the matrix has no
        value, the validator uses distance x 1.33, so we do the same."""
        if u in self.durations and v in self.durations[u]:
            return round(self.durations[u][v])
        return round(self.dist(u, v) * 1.33)

    def open(self, u):
        return self.nodes[u]["tw_open"]

    def close(self, u):
        return self.nodes[u]["tw_close"]

    def service(self, u):
        return self.nodes[u]["service_time"]

    def demand(self, u):
        return self.nodes[u]["demand"]

    def pickup(self, u):
        return self.nodes[u]["pickup"]

    def path_min(self, path):
        """Total driving time along a path, e.g. [DS_1, PL_3, PL_7, DS_1]."""
        total = 0
        for i in range(len(path) - 1):
            total = total + self.tt(path[i], path[i + 1])
        return total


def read_json(path):
    """Read the file; if it is not valid JSON, say on which line (instance 09 has "23A")."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        lines = e.doc.splitlines()
        bad = ""
        if 0 < e.lineno <= len(lines):
            bad = lines[e.lineno - 1].strip()
        raise InstanceError(f"invalid JSON at line {e.lineno}, column {e.colno}: {e.msg} -> '{bad}'") from None


def cost_in_cents(echelon, key_cents, key_euros, default_euros):
    """The files give each cost in cents and in euros; use cents when present."""
    if key_cents in echelon:
        return echelon[key_cents]
    return round(echelon.get(key_euros, default_euros) * 100)


def load_instance(path):
    data = read_json(path)
    if "nodes" not in data or "fleet" not in data:
        raise InstanceError("missing section 'nodes' or 'fleet'")
    fleet = data["fleet"]
    if "echelon_1" not in fleet or "echelon_2" not in fleet:
        raise InstanceError("missing section 'echelon_1' or 'echelon_2'")
    truck = fleet["echelon_1"]
    van = fleet["echelon_2"]

    # 1. every node: unique id, and every field is a number
    nodes = {}
    problems = []
    for n in data["nodes"]:
        nid = n.get("id")
        if nid in nodes:
            problems.append(f"duplicate node id {nid}")
        node = dict(n)
        for k in ("demand", "pickup", "service_time"):      # missing = 0
            if k not in node:
                node[k] = 0
        for k in ("x", "y", "demand", "pickup", "tw_open", "tw_close", "service_time"):
            v = node.get(k)
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                problems.append(f"{nid}: field '{k}' is not a number ({v!r})")
        nodes[nid] = node
    if problems:
        raise InstanceError("; ".join(problems))

    # 2. fill in the Instance
    inst = Instance()
    meta = data.get("metadata", {})
    inst.name = meta.get("name") or meta.get("benchmark_name") or os.path.splitext(os.path.basename(path))[0]
    inst.nodes = nodes
    dps = [i for i in nodes if nodes[i].get("type") == "DP"]
    inst.dp = dps[0] if dps else None
    inst.hubs = [i for i in nodes if nodes[i].get("type") == "DS"]
    inst.customers = [i for i in nodes if nodes[i].get("type") == "PL"]
    inst.durations = data.get("duration_matrix_min", {})
    inst.cap_t = truck.get("capacity", 350)
    inst.cap_v = van.get("capacity", 65)
    inst.fixed_t = cost_in_cents(truck, "fixed_cost_cents", "fixed_cost", 280.0)
    inst.fixed_v = cost_in_cents(van, "fixed_cost_cents", "fixed_cost", 85.0)
    inst.min_t = cost_in_cents(truck, "cost_per_minute_cents", "cost_per_minute", 1.30)
    inst.min_v = cost_in_cents(van, "cost_per_minute_cents", "cost_per_minute", 0.60)
    inst.dmax_t = truck.get("max_duration", 600)
    inst.dmax_v = van.get("max_duration", 480)

    # 3. checks that make the instance impossible to solve
    if len(dps) != 1:
        problems.append(f"expected exactly one DP, found {len(dps)}")
    if len(inst.hubs) == 0:
        problems.append("no DS hub")
    for c in inst.customers:
        n = nodes[c]
        if n["demand"] < 0 or n["pickup"] < 0:
            problems.append(f"{c}: negative demand or pickup")
        # an order bigger than a van cannot be served: orders cannot be split (16), C11
        if n["demand"] > inst.cap_v or n["pickup"] > inst.cap_v:
            problems.append(f"{c}: order of {n['demand']} delivered / {n['pickup']} collected exceeds the "
                            f"van capacity {inst.cap_v}, and orders cannot be split")
        if n["tw_open"] > n["tw_close"]:
            problems.append(f"{c}: time window [{n['tw_open']}, {n['tw_close']}] closes before it opens")
    if problems:
        raise InstanceError("; ".join(problems))
    return inst


def simple_lower_bound(inst, min_vans_per_hub=0):
    """A cost that no solution can beat (see "Bounds" in the maths model):
      - at least ceil(total demand / truck capacity) truck routes, and the same for vans
        (and at least 2 vans per hub with the Group 1 rules)
      - every customer is entered once: at least its shortest incoming arc
      - every truck route drives at least DP -> closest hub -> DP"""
    total = 0
    for c in inst.customers:
        total = total + inst.demand(c)
    trucks = max(1, math.ceil(total / inst.cap_t))
    vans = max(math.ceil(total / inst.cap_v), len(inst.hubs) * min_vans_per_hub)

    van_minutes = 0
    for c in inst.customers:
        shortest = None
        for i in inst.hubs + inst.customers:
            if i != c and (shortest is None or inst.tt(i, c) < shortest):
                shortest = inst.tt(i, c)
        van_minutes = van_minutes + shortest

    shortest_trip = None
    for h in inst.hubs:
        trip = inst.tt(inst.dp, h) + inst.tt(h, inst.dp)
        if shortest_trip is None or trip < shortest_trip:
            shortest_trip = trip
    truck_minutes = trucks * shortest_trip

    return trucks * inst.fixed_t + vans * inst.fixed_v + van_minutes * inst.min_v + truck_minutes * inst.min_t


def distance_lower_bound(inst):
    """Geometric lower bound on the kilometres driven (Euclidean distance, rounded as the
    validator does). Returns (van km, truck km).
      - vans: every customer is entered once, so at least its shortest incoming arc
      - trucks: at least ceil(total demand / truck capacity) truck routes, and every hub must
        be visited. With few hubs we try every way to share the hubs between the routes (and
        every visiting order); with many hubs that is too slow, so we only count k round trips
        to the closest hub."""
    import itertools

    van_km = 0
    for c in inst.customers:
        shortest = None
        for i in inst.hubs + inst.customers:
            if i != c and (shortest is None or inst.dist(i, c) < shortest):
                shortest = inst.dist(i, c)
        van_km = van_km + shortest

    total = 0
    for c in inst.customers:
        total = total + inst.demand(c)
    k = max(1, math.ceil(total / inst.cap_t))

    def trip_km(order):
        path = [inst.dp] + list(order) + [inst.dp]
        km = 0
        for i in range(len(path) - 1):
            km = km + inst.dist(path[i], path[i + 1])
        return km

    hubs = inst.hubs
    shortest_trip = min(trip_km([h]) for h in hubs)
    if len(hubs) > 6:
        return van_km, k * shortest_trip

    # n_trips routes share the hubs; if k > n_trips, the other k - n_trips routes still drive at
    # least the shortest round trip each
    best = None
    for n_trips in range(min(k, len(hubs)), len(hubs) + 1):
        # give each hub a trip number 0 .. n_trips-1; every trip must get at least one hub
        for assign in itertools.product(range(n_trips), repeat=len(hubs)):
            groups = []
            for j in range(n_trips):
                groups.append([hubs[i] for i in range(len(hubs)) if assign[i] == j])
            if any(len(g) == 0 for g in groups):
                continue
            km = max(0, k - n_trips) * shortest_trip
            for g in groups:
                km = km + min(trip_km(order) for order in itertools.permutations(g))
            if best is None or km < best:
                best = km
    return van_km, best
