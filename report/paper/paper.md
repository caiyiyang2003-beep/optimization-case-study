---
title: "Optimization case study, Group 1"
author: "Yiyang Cai, Yiming Liang, Yunzhen Wang, Damla"
date: "December 2026"
---

# 1. Introduction

This report presents the work of Group 1 on the optimization case study of the course. The case concerns Titan Freight, a parcel company that plans its deliveries in two echelons: trucks bring goods from a central depot to relay hubs, and vans deliver them from the hubs to the customers within time windows. Our task was to model this planning problem, to develop an algorithm that produces feasible plans for the ten benchmark instances, and to present the results in a way that shows the company what it would gain by using it.

The report is organised as follows. Section 2 describes the problem and our audit of the plan Titan uses today. Section 3 summarises the mathematical model. Section 4 presents the solution method: a nearest-neighbour construction followed by an iterated local search (ILS). Section 5 explains which indicators we use to evaluate a plan and why, and Section 6 reports the results on all instances. Section 7 concludes with our recommendations to Titan Freight. Appendix A gives the complete mathematical model, and Appendix B lists the files we submit and how to run them.

# 2. Problem description

Titan Freight serves its customers from one depot (DP) through several relay hubs (DS). Trucks (capacity 350 packages, shift 600 min, 280 € per route + 1.30 € per driving minute) supply the hubs. Vans (65 packages, shift 480 min, 85 € per route + 0.60 € per minute) leave a hub, serve customers within their time windows, deliver parcels and collect returns, and come back to the same hub. A van may only take goods that a truck has already unloaded at its hub. In addition, Group 1 has a hub agreement: every hub sends out at least 2 van routes, and no hub more than $\lceil t/2 \rceil$ of the $t$ van routes of the day. The objective is the total daily cost (fixed cost per route plus driving time, course cost method V2).

**The legacy plan is not executable.** Our audit of the plan currently used on the medium instance (35 customers, 3 hubs) finds 27 violations, and traces every one of them to three planning decisions (Table 3):

- every van leaves at 07:30, whatever the trucks do, so 13 vans leave before their goods have arrived, and 4 vans wait so long that their shift exceeds 8 h;
- customers are visited in the order of their customer number, not of their time window, so 7 customers are served after their window closes;
- a single truck supplies the three hubs with 624 packages, 178 % of its capacity.

The legacy file also declares a cost that does not match its own routes. For Titan the issue is therefore not only cost: the current plan has to be corrected by hand every day.

# 3. Model

We formulate the problem as a two-echelon vehicle routing problem with time windows, pickups and truck–van synchronisation at the hubs. This section gives the structure of the model; the complete mixed-integer formulation, with every set, parameter, variable and constraint, is in Appendix A, and the constraint numbers below refer to it.

**Sets and data.** $0$ is the depot, $H$ the hubs and $C$ the customers; $\mathcal{T}$ and $\mathcal{V}$ are the possible truck and van routes. $\tau_{ij}$ is the driving time (min) from $i$ to $j$ in the duration matrix; $d_i$ and $p_i$ are the packages delivered to and collected from customer $i$; $[a_i, b_i]$ is the time window of node $i$.

**Decisions.** $x^t_{ij}, x^v_{ij} \in \{0,1\}$ are 1 if truck $t$ or van $v$ drives from $i$ to $j$; $y_t, y_v \in \{0,1\}$ are 1 if the route is used; $q_{ts}$ is the quantity truck $t$ unloads at hub $s$; $T_i$ is the time service starts at customer $i$. Trucks drive DP → hubs → DP, vans hub → customers → same hub.

**Objective** (cost method V2: fixed cost per route plus cost per driving minute):
$$\min Z = 280 \sum_{t \in \mathcal{T}} y_t + 85 \sum_{v \in \mathcal{V}} y_v + 1.30 \sum_{t \in \mathcal{T}} \sum_{i,j} \tau_{ij}\, x^t_{ij} + 0.60 \sum_{v \in \mathcal{V}} \sum_{i,j} \tau_{ij}\, x^v_{ij}$$

**Constraints.** The model has seven groups of constraints:

- truck routes and truck capacity of 350 packages (1)–(5), and truck timing with the 600 min shift (6)–(11);
- van routes: each customer is served exactly once, $\sum_{v \in \mathcal{V}} w_{vj} = 1$ for all $j \in C$ (12)–(17);
- van load: the load never exceeds 65 packages after any stop, pickups included (18)–(22);
- van timing: time windows $a_j \le T_j \le b_j$, a vehicle may wait but never arrive late, and the 480 min shift (23)–(28);
- synchronisation: a van leaves its hub only with packages that a truck has already unloaded there (29)–(33);
- the Group 1 rules: if $n_s$ is the number of van routes leaving hub $s$ and $t = \sum_{s \in H} n_s$, then $2 \le n_s \le \lceil t/2 \rceil$ for every hub $s$ (36)–(37).

**Lower bound.** Relaxing the routing structure gives a valid lower bound on the cost: the minimum number of truck and van routes times their fixed costs, plus a lower bound on the driving time of each echelon (every customer and every hub must be entered at least once). On the medium instance it is 2 031.50 €. The optimum lies between this bound and the cost of our best plan, so the bound tells the company how much could still be gained at most.

The exact model cannot be solved at Titan's scale (35 to 75 customers, up to 18 hubs), so we use heuristics, and check every plan they produce against the model.

# 4. Solution method

**Data checks.** Before solving, the instance is read and checked: missing fields, invalid numbers, orders larger than a van, windows that no van can reach. Four of the ten benchmark files fail these checks (Table 1). With the instructor's agreement we made the smallest correction that makes each usable; the original files are not changed. For Titan, this means that a bad record in the order system stops the planner with a clear message rather than producing a wrong plan.

Table: **Table 1.** Faulty instances and our corrections (src/clean_instances.py).

| Instance | Problem found | Correction |
|---|---|---|
| 05 suburban | window of PL_1 closes (07:30) before any van can arrive (07:45) | window closes at 08:00 |
| 07 regional | PL_14 orders 74 packages, a van holds 65, orders cannot be split | 65 packages |
| 08 legacy CRM | PL_18 orders 10 000 000 packages (other customers: 15–26) | 20, the median of the others |
| 09 urban | file is not valid JSON: `"demand": 23A` | 23 (the total then matches the file's own metadata) |

**Construction (greedy).** (1) Vans by nearest neighbour: a van starts at the closest feasible (hub, customer) pair and keeps driving to the closest customer that still fits its capacity, the time windows and the shift. "Closest" means shortest driving time, the quantity the cost depends on. (2) Repair of the Group 1 rules: while a rule is broken, the cheapest customer move to a hub that needs a van. (3) Trucks: full direct trucks above 350 packages, the rest by nearest neighbour from the depot. (4) Stock check hub by hub: a hub that runs short gets its own truck. The construction takes less than 0.03 s on every instance.

**Iterated local search.** Starting from the greedy plan, the ILS repeats: a variable neighbourhood descent with 2-opt and swap moves, best improvement; a perturbation that removes 10 % of the customers at random and reinserts each at its cheapest feasible place; acceptance of the new plan if it costs less than 1.02 times the best one found. It stops after 60 s. Each candidate passes the same feasibility checks as the construction. We chose the two neighbourhoods by testing 20 configurations on all instances: 2-opt + swap had the lowest mean cost over 5 seeds (0.29 % above the best mean per instance; 2-opt + Or-opt 0.39 %, Figure 1).

![**Figure 1.** Choice of the two neighbourhoods of the ILS: mean gap to the best mean cost, 5 seeds × 60 s on each of the six original instances. The pair we use is in blue.](../figures/fig4_tuning.png){width=72%}

**Validation.** Every plan is written in the course format and checked by the course validator. All 20 plans (greedy and ILS, ten instances) are accepted with 0 violations.

# 5. Evaluation indicators

A planner at Titan does not ask for a mean cost over random seeds; they ask whether the plan can be run tomorrow morning, what it costs, how much of that saving is guaranteed, and how far it is from the best possible plan. We therefore report the following indicators, each tied to a finding of this case.

Table: **Table 2.** The indicators we report, and why.

| Indicator | Question of the planner | Why this one for Titan |
|---|---|---|
| Violations, customers on time | Can the plan be run as it is? | The legacy plan cannot (27 violations). A cheaper plan that has to be corrected by hand saves nothing. |
| Daily cost and cost per delivery | What does a day cost? | The objective of the case; the cost per delivery compares instances of different sizes. |
| Saving in the **worst** of 5 runs | What saving can I count on? | The ILS is random. The worst run is the saving the company gets even when the search is unlucky; a mean would hide this. |
| Gap to the lower bound | Is there still much to gain? | Without an exact solver, the bound limits how far we can be from the optimum. |

We did not use distance alone (the cost is charged on driving time, not on kilometres), nor comparisons with published benchmark results (Titan's instances are its own; no published results exist for them).

# 6. Results

All results use the cost method V2. Instances 05, 07, 08 and 09 are our corrected versions (marked *). ILS: 5 seeds (0 to 4), 60 s each.

## 6.1 Against the legacy plan

Our ILS plan is the only one of the three that is both feasible and cheaper than the legacy plan (Figure 2). The greedy plan is feasible but costs 30 % more than the legacy plan; the ILS removes that extra cost and goes 1.5 % below the legacy cost, while also respecting the windows, the shifts, the truck capacity and the stock at the hubs, which the legacy plan does not. It needs one truck more than the legacy plan (whose single truck is overloaded) but three vans fewer, and drives 3.2 fewer hours a day. The cost is at most 23.2 % above the optimum (lower bound 2 031.50 €).

Table: **Table 3.** Legacy plan against our plans, medium instance (35 customers, 3 hubs).

| Indicator | Legacy | Our greedy | Our ILS |
|---|---|---|---|
| Violations | 27 | **0** | **0** |
| Customers served on time | 80 % | 100 % | **100 %** |
| Vans leaving before their goods arrive | 13 | 0 | 0 |
| Van shifts over 8 h | 4 | 0 | 0 |
| Truck load / capacity | 178 % | 59 % | 89 % |
| Daily cost (€) | 2 541.20 | 3 294.00 | **2 502.80** |
| Cost per delivery (€) | 72.61 | 94.11 | **71.51** |
| Truck / van routes | 1 / 13 | 3 / 12 | **2 / 10** |
| Driving hours | 26.8 | 32.7 | **23.6** |
| Kilometres | 787 | 1 030 | **751** |

![**Figure 2.** Medium instance: (a) legacy plan, (b) greedy, (c) ILS. Thick grey lines: truck routes; colours: van routes of each hub.](../figures/fig1_routes_medium.png)

## 6.2 Cost on every instance

Over the ten instances, the ILS saves 3 573 € per day against the construction, and 2 887 € even if every instance gets its least lucky run (Figure 4). On every instance except the medium one, the worst run is at most 2 % above the best; the medium instance varies much (2 502.80 € to 2 828.00 €), so for it we recommend running several seeds and keeping the best, which takes 60 s per seed and can run in parallel. The remaining gap to the lower bound (4 % to 25 %, Figure 3) is an upper limit: the bound ignores the routing structure, so the true distance to the optimum is smaller. Fixed costs are 56 % to 74 % of the bill, which is why the ILS gains most by removing whole routes (Table 3: one truck and two vans fewer than the greedy plan on the medium instance).

Table: **Table 4.** Daily cost on all instances (€). Saved $= 1 - Z_{\text{ILS}} / Z_{\text{greedy}}$; Gap $= (Z_{\text{ILS best}} - LB) / LB$, with $LB$ the lower bound.

| Instance | Customers / hubs | Greedy | ILS best | ILS worst | Saved (best) | Saved (worst) | € / delivery | Trucks / vans | Gap |
|---|---|---|---|---|---|---|---|---|---|
| 01 toy | 2 / 1 | 494.00 | 494.00 | 494.00 | 0 % | 0 % | 247.00 | 1 / 1 | 3.8 % |
| 02 small | 8 / 2 | 1 029.00 | 959.40 | 959.40 | 7 % | 7 % | 119.92 | 1 / 4 | 16.1 % |
| 03 medium | 35 / 3 | 3 294.00 | 2 502.80 | 2 828.00 | 24 % | 14 % | 71.51 | 2 / 10 | 23.2 %† |
| 04 district | 50 / 3 | 3 720.60 | 3 333.40 | 3 333.40 | 10 % | 10 % | 66.67 | 3 / 18 | 17.4 % |
| 05 suburban* | 52 / 4 | 4 632.80 | 4 214.40 | 4 214.40 | 9 % | 9 % | 81.05 | 4 / 21 | 19.1 % |
| 06 micro-hubs | 54 / 18 | 5 363.40 | 5 257.40 | 5 312.40 | 2 % | 1 % | 97.36 | 3 / 36 | 21.3 % |
| 07 regional* | 58 / 3 | 5 938.00 | 5 820.00 | 5 890.00 | 2 % | 1 % | 100.34 | 5 / 28 | 25.0 % |
| 08 legacy CRM* | 60 / 3 | 4 772.80 | 4 544.80 | 4 636.90 | 5 % | 3 % | 75.75 | 4 / 20 | 24.3 % |
| 09 urban* | 64 / 4 | 5 476.70 | 5 001.00 | 5 053.60 | 9 % | 8 % | 78.14 | 5 / 24 | 16.2 % |
| 10 metropolis | 75 / 3 | 8 073.50 | 7 094.60 | 7 185.60 | 12 % | 11 % | 94.59 | 6 / 34 | 19.2 % |
| **All** | 458 | 42 794.80 | 39 221.80 | 39 907.70 | **8 %** | **7 %** | | | |

† lower bound of the report (2 031.50 €); the simpler bound used for the other rows gives 38.3 %.

![**Figure 3.** Cost of each plan divided by the simple lower bound of each instance (1 = the bound). Circles: greedy; diamonds: best ILS run; bar: range of the 5 ILS runs, tick: their mean.](../figures/fig2_cost_vs_bound.png){width=64%}

![**Figure 4.** Cost saved against the greedy plan, best and worst of 5 ILS runs.](../figures/fig6_business_value.png){width=58%}

Figure 5 shows where the money goes in the best ILS plans. Except on the toy instance, van routes make up most of the bill, and their fixed cost (85 € per route) weighs more than their driving time on every instance; this is why removing a single van route is worth more to the ILS than shortening several routes. Figure 6 shows the effect on the largest instance: the greedy plan sends vans across the region to customers that are closer to another hub, while the ILS keeps each hub's customers together, with two van routes fewer and 12 % lower cost.

![**Figure 5.** Daily cost of the best ILS plan of each instance, split into fixed and driving cost of trucks and vans; the label gives the share of fixed cost.](../figures/fig7_cost_breakdown.png){width=76%}

![**Figure 6.** Largest instance (10 metropolis, 75 customers, 3 hubs): (a) greedy, (b) ILS. Thick grey lines: truck routes; colours: van routes of each hub.](../figures/fig5_routes_metropolis.png){width=72%}

## 6.3 Speed

The construction takes less than 0.03 s on every instance and the ILS stops at 60 s, during which it makes about 10 000 iterations on the medium instance and 2 000 on the largest. A full day's plan is thus ready within one minute, which also lets the planner re-plan in the morning when orders change, or compare scenarios (another hub agreement, another fleet) during a meeting. Figure 7 shows how the search progresses: most of the gain is found in the first seconds, and the later improvements come from the perturbation, which moves the search from one local optimum to a better one (the steps at 38 s on the medium instance and 21 s on the micro-hub network).

![**Figure 7.** Progress of the best ILS run on four instances: cost of the current solution (grey) and of the best solution found so far (blue).](../figures/fig3_convergence.png){width=72%}

# 7. Conclusion and recommendations

We modelled Titan Freight's two-echelon delivery problem and solved it with a construction heuristic followed by an iterated local search. The main findings are the following. The legacy plan cannot be run as written (27 violations on the medium instance), whereas all our plans are accepted by the validator on the ten instances. On the medium instance our plan is also 1.5 % cheaper than the legacy plan. Over all instances the ILS saves 8 % against the construction, and 7 % in its least lucky run.

From these results we recommend to Titan Freight:


1. Replace the legacy plan: ours is executable as written (0 violations on all instances) and cheaper (−1.5 % on the medium instance, where the legacy plan is not even feasible).
2. Run the ILS for 60 s with several seeds in parallel and keep the best plan; this secures the worst-case saving of Table 4 (7 % over all instances against the construction).
3. Keep the data checks: they found four corrupted order files, including an order of 10 million packages, before any plan was made.


# Appendix A. Complete mathematical model

Times are in minutes from midnight and costs in cents, the units of the validator.

**Sets.** $0$: the depot (DP); $H$: the hubs (DS); $C$: the customers; $N^1 = \{0\} \cup H$: nodes of the truck network; $N^2 = H \cup C$: nodes of the van network; $\mathcal{T}$, $\mathcal{V}$: truck and van routes (upper bounds on their number; each route is run by its own vehicle).

**Parameters.** $d_i$, $p_i$: delivery and pickup of customer $i$; $s_i$: service time at node $i$; $[a_i, b_i]$: time window of node $i$; $\tau_{ij}$: driving time; $Q^T = 350$, $Q^V = 65$: capacities; $F^T = 28\,000$, $F^V = 8\,500$: fixed cost per route; $c^T = 130$, $c^V = 60$: cost per driving minute; $D^T = 600$, $D^V = 480$: maximum shift; $M = 1440$ and $M_L = Q^V + \max_i p_i$: big constants.

**Variables.**

| Variable | Domain | Meaning |
|---|---|---|
| $x^t_{ij}$ | $\{0,1\}$ | truck $t$ drives from $i$ to $j$ ($i, j \in N^1$) |
| $y_t$ | $\{0,1\}$ | truck $t$ is used |
| $q_{ts}$ | $\ge 0$ | quantity truck $t$ unloads at hub $s$ |
| $S_t$, $U_{ts}$, $E_t$ | $\ge 0$ | departure from the DP, start of unloading at hub $s$, return to the DP |
| $x^v_{ij}$ | $\{0,1\}$ | van $v$ drives from $i$ to $j$ ($i, j \in N^2$) |
| $y_v$, $z_{vs}$, $w_{vi}$ | $\{0,1\}$ | van $v$ is used; is based at hub $s$; serves customer $i$ |
| $L_v$, $\ell_{vi}$ | $\ge 0$ | load of van $v$ at departure; after serving customer $i$ |
| $S_v$, $E_v$, $T_i$ | $\ge 0$ | van departure, van return, service start at customer $i$ |
| $f_{tsv}$ | $\ge 0$ | packages unloaded by truck $t$ at hub $s$ and loaded onto van $v$ |
| $g_{tsv}$ | $\{0,1\}$ | van $v$ takes stock from truck $t$'s unloading at hub $s$ |

**Objective.**
$$\min Z = F^T \sum_{t \in \mathcal{T}} y_t + F^V \sum_{v \in \mathcal{V}} y_v + c^T \sum_{t \in \mathcal{T}} \sum_{i,j \in N^1} \tau_{ij} x^t_{ij} + c^V \sum_{v \in \mathcal{V}} \sum_{i,j \in N^2} \tau_{ij} x^v_{ij}$$

**Truck routing.**

| | Constraint | Meaning |
|---|---|---|
| (1) | $\sum_{s \in H} x^t_{0s} = y_t \quad \forall t$ | a used truck leaves the DP once |
| (2) | $\sum_{s \in H} x^t_{s0} = y_t \quad \forall t$ | and returns to it once |
| (3) | $\sum_{i \in N^1} x^t_{is} = \sum_{j \in N^1} x^t_{sj} \le y_t \quad \forall t, s \in H$ | flow conservation; each hub at most once per route |
| (4) | $\sum_{s \in H} q_{ts} \le Q^T y_t \quad \forall t$ | truck capacity |
| (5) | $q_{ts} \le Q^T \sum_{i \in N^1} x^t_{is} \quad \forall t, s \in H$ | unload only at a visited hub |

**Truck timing.**

| | Constraint | Meaning |
|---|---|---|
| (6) | $a_0 \le S_t, \; E_t \le b_0 \quad \forall t$ | DP opening hours |
| (7) | $U_{ts} \ge S_t + \tau_{0s} - M(1 - x^t_{0s}) \quad \forall t, s \in H$ | arrival at the first hub |
| (8) | $U_{tj} \ge U_{ti} + s_i + \tau_{ij} - M(1 - x^t_{ij}) \quad \forall t, i \ne j \in H$ | time between hubs (no subtours) |
| (9) | $E_t \ge U_{ts} + s_s + \tau_{s0} - M(1 - x^t_{s0}) \quad \forall t, s \in H$ | return to the DP |
| (10) | $a_s \le U_{ts} \le b_s + M(1 - \sum_{i} x^t_{is}) \quad \forall t, s \in H$ | arrive before the hub closes |
| (11) | $E_t - S_t \le D^T \quad \forall t$ | truck shift, 600 min |

**Van routing.**

| | Constraint | Meaning |
|---|---|---|
| (12) | $\sum_{s \in H} z_{vs} = y_v \quad \forall v$ | a used van belongs to one hub |
| (13) | $\sum_{j \in C} x^v_{sj} = z_{vs} \quad \forall v, s \in H$ | it leaves its hub once |
| (14) | $\sum_{i \in C} x^v_{is} = z_{vs} \quad \forall v, s \in H$ | and returns to the same hub |
| (15) | $\sum_{i \in N^2} x^v_{ij} = \sum_{k \in N^2} x^v_{jk} = w_{vj} \quad \forall v, j \in C$ | flow conservation |
| (16) | $\sum_{v \in \mathcal{V}} w_{vj} = 1 \quad \forall j \in C$ | each customer served once, no split |
| (17) | $x^v_{ss'} = 0 \quad \forall v, s, s' \in H$ | no hub-to-hub van leg |

**Van load with pickups.**

| | Constraint | Meaning |
|---|---|---|
| (18) | $L_v = \sum_{j \in C} d_j w_{vj} \quad \forall v$ | load at departure |
| (19) | $L_v \le Q^V y_v \quad \forall v$ | capacity at departure |
| (20) | $\ell_{vj} \ge L_v - d_j + p_j - M_L(1 - \sum_{s \in H} x^v_{sj}) \quad \forall v, j \in C$ | load after the first customer |
| (21) | $\ell_{vj} \ge \ell_{vi} - d_j + p_j - M_L(1 - x^v_{ij}) \quad \forall v, i \ne j \in C$ | load after each later customer |
| (22) | $\ell_{vj} \le Q^V \quad \forall v, j \in C$ | capacity after every stop |

**Van timing.**

| | Constraint | Meaning |
|---|---|---|
| (23) | $T_j \ge S_v + \tau_{sj} - M(1 - x^v_{sj}) \quad \forall v, s \in H, j \in C$ | arrival at the first customer |
| (24) | $T_j \ge T_i + s_i + \tau_{ij} - M(1 - \sum_{v} x^v_{ij}) \quad \forall i \ne j \in C$ | time between customers (no subtours) |
| (25) | $E_v \ge T_i + s_i + \tau_{is} - M(1 - x^v_{is}) \quad \forall v, i \in C, s \in H$ | return to the hub |
| (26) | $a_j \le T_j \le b_j \quad \forall j \in C$ | time windows; an early van waits |
| (27) | $S_v \ge a_s - M(1 - z_{vs}), \; E_v \le b_s + M(1 - z_{vs}) \quad \forall v, s \in H$ | hub opening hours |
| (28) | $E_v - S_v \le D^V \quad \forall v$ | van shift, 480 min, waiting included |

**Synchronisation and hub stock.**

| | Constraint | Meaning |
|---|---|---|
| (29) | $\sum_{t \in \mathcal{T}} \sum_{s \in H} f_{tsv} = L_v \quad \forall v$ | a van's load comes from truck unloads |
| (30) | $f_{tsv} \le Q^V z_{vs} \quad \forall t, s \in H, v$ | only from its own hub |
| (31) | $\sum_{v \in \mathcal{V}} f_{tsv} = q_{ts} \quad \forall t, s \in H$ | what a truck unloads is what the vans take |
| (32) | $f_{tsv} \le Q^V g_{tsv} \quad \forall t, s \in H, v$ | links quantity and binary |
| (33) | $S_v \ge U_{ts} + s_s - M(1 - g_{tsv}) \quad \forall t, s \in H, v$ | a van leaves after its truck has unloaded |

**Fleet, Group 1 rules and domains.**

| | Constraint | Meaning |
|---|---|---|
| (34) | none | no fleet limit (confirmed by the instructor) |
| (35) | $y_t \ge y_{t+1}, \; y_v \ge y_{v+1}$ | optional symmetry breaking |
| (36) | $\sum_{v \in \mathcal{V}} z_{vs} \ge 2 \quad \forall s \in H$ | at least 2 van routes per hub |
| (37) | $2 \sum_{v \in \mathcal{V}} z_{vs} \le \sum_{v \in \mathcal{V}} y_v + 1 \quad \forall s \in H$ | at most $\lceil t/2 \rceil$ of the $t$ van routes per hub |
| (38) | $x, y, z, w, g \in \{0,1\}; \; q, f, L, \ell, S, U, E, T \ge 0$ | domains |

**Main assumptions.** Service starts inside the window, so a vehicle may arrive early and wait but not late, and service may end after closing. A shift starts when the vehicle leaves the DP or its hub, and includes driving, service and waiting. Pickups are unloaded at the van's hub and stay there, so they use no truck capacity. Fixed costs are charged per route. Rules (36)–(37) apply only to instances with more than one hub.

# Appendix B. Submitted files

| File | Content |
|---|---|
| `report.pdf` | this report |
| `src/instance_tools.py` | reads and checks an instance; lower bound |
| `src/greedy_nn.py` | construction heuristic (nearest neighbour, Group 1 repair, trucks, stock check) |
| `src/ils.py` | iterated local search |
| `src/make_figures.py`, `src/plot_solution.py` | the figures of this report |
| `data/cleaned/` | the four corrected instances 05, 07, 08 and 09 (Table 1) |
| `solutions/*_greedy.json`, `solutions/*_ils.json` | our 20 plans (greedy and best ILS run, ten instances), in the course format |
| `solutions/ils_summary.md`, `solutions/*_ils_progress.csv` | best, mean and worst cost over the 5 seeds; search log of the best run |
| `solutions/vnd_comparison.md` | the neighbourhood test of Figure 1 |

The code needs Python 3 (matplotlib only for the figures) and the course files `scripts/evaluate_solution.py` and `data/instances/`. `greedy_nn.py` solves the instance named at the top of the file; `ils.py` takes the instance, the output file, the time limit and the seed as arguments (`python3 src/ils.py --help`). Our ILS results are the best of seeds 0 to 4 on each instance, 60 s per run.
