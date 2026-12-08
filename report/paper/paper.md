---
title: "Feasible, cheaper and robust to delays: two-echelon delivery planning for Titan Freight"
subtitle: "Optimization case study, Group 1 (team1)"
date: "December 2026"
---

**Abstract.** Titan Freight delivers parcels in two echelons: heavy trucks bring goods from a central depot to relay hubs, and vans deliver them from the hubs to customers within time windows. The plan the company uses today cannot be run as written: on the medium instance it breaks 27 constraints, all caused by three planning decisions. We model the problem as a mixed-integer program, then solve it with a nearest-neighbour construction and an iterated local search (ILS). Every plan we produce is checked against all the constraints and accepted by the course validator, on all ten instances. On the medium instance our plan is 1.5 % cheaper than the legacy plan and violates nothing. Across all instances, the ILS saves 8 % over the construction, and still 7 % in its least lucky run. A final re-timing step, which costs nothing, keeps every customer on time when every van leg takes 20 % longer; with the solver's own timing, 193 of 458 customers would be late. We also measure what the Group 1 hub rules cost: nothing on most instances, but 30 % of the daily cost on the network with 18 micro-hubs, where the minimum of two vans per hub doubles the van fleet. We chose these indicators because they answer the questions a planner at Titan asks before adopting a new tool, Section 5 explains each choice, and Section 4 tests each design choice of the method.

# 1. The business problem

Titan Freight serves its customers from one depot (DP) through several relay hubs (DS). Trucks (capacity 350 packages, shift 600 min, 280 € per route + 1.30 € per driving minute) supply the hubs. Vans (65 packages, shift 480 min, 85 € per route + 0.60 € per minute) leave a hub, serve customers within their time windows, deliver parcels and collect returns, and come back to the same hub. A van may only take goods that a truck has already unloaded at its hub. In addition, Group 1 has a hub agreement: every hub sends out at least 2 van routes, and no hub more than ⌈t/2⌉ of the t van routes of the day. The objective is the total daily cost (fixed cost per route plus driving time, course cost method V2).

**The legacy plan is not executable.** Our audit of the plan currently used on the medium instance (35 customers, 3 hubs) finds 27 violations, and traces every one of them to three planning decisions (Table 4):

- every van leaves at 07:30, whatever the trucks do, so 13 vans leave before their goods have arrived, and 4 vans wait so long that their shift exceeds 8 h;
- customers are visited in the order of their customer number, not of their time window, so 7 customers are served after their window closes;
- a single truck supplies the three hubs with 624 packages, 178 % of its capacity.

The legacy file also declares a cost that does not match its own routes. For Titan the issue is therefore not only cost: the current plan has to be corrected by hand every day.

# 2. Model

We formulate the problem as a two-echelon vehicle routing problem with time windows, pickups and truck–van synchronisation at the hubs (Perboli et al., 2011; Cuda et al., 2015). The full mixed-integer model is in Chapter 3 of our report; we summarise it here.

**Decisions.** Truck routes DP → hubs → DP, with the quantity unloaded at each hub; van routes hub → customers → same hub; all arrival and departure times.

**Objective.** min Z = 280 Σ y_t + 85 Σ y_v + 1.30 Σ τ_ij x^T_ij + 0.60 Σ τ_ij x^V_ij, where y counts routes, x are the arcs used and τ the driving times of the duration matrix.

**Constraints.** Each customer is served exactly once; truck and van capacities, with the pickups collected on the way; time windows (a vehicle may wait, never arrive late); shift lengths (600 / 480 min, waiting included); a hub's stock, at every van departure, must cover all vans gone so far (synchronisation); the two Group 1 rules.

**Lower bound.** Relaxing the routing structure gives a valid lower bound on the cost: the minimum number of truck and van routes times their fixed costs, plus a lower bound on the driving time of each echelon (every customer and every hub must be entered at least once). On the medium instance it is 2 031.50 €. The optimum lies between this bound and the cost of our best plan, so the bound tells the company how much could still be gained at most.

The exact model cannot be solved at Titan's scale (35 to 75 customers, up to 18 hubs), so we use heuristics, and check every plan they produce against the model.

# 3. Method

**Data checks.** Before solving, the instance is read and checked: missing fields, invalid numbers, orders larger than a van, windows that no van can reach. Four of the ten benchmark files fail these checks (Table 1). With the instructor's agreement we made the smallest correction that makes each usable; the original files are not changed. For Titan, this means that a bad record in the order system stops the planner with a clear message rather than producing a wrong plan.

Table: **Table 1.** Faulty instances and our corrections (src/clean_instances.py).

| Instance | Problem found | Correction |
|---|---|---|
| 05 suburban | window of PL_1 closes (07:30) before any van can arrive (07:45) | window closes at 08:00 |
| 07 regional | PL_14 orders 74 packages, a van holds 65, orders cannot be split | 65 packages |
| 08 legacy CRM | PL_18 orders 10 000 000 packages (other customers: 15–26) | 20, the median of the others |
| 09 urban | file is not valid JSON: `"demand": 23A` | 23 (the total then matches the file's own metadata) |

**Construction (greedy).** (1) Vans by nearest neighbour: a van starts at the closest feasible (hub, customer) pair and keeps driving to the closest customer that still fits its capacity, the time windows and the shift. "Closest" means shortest driving time, the quantity the cost depends on. (2) Repair of the Group 1 rules: while a rule is broken, the cheapest customer move to a hub that needs a van. (3) Trucks: full direct trucks above 350 packages, the rest by nearest neighbour from the depot. (4) Stock check hub by hub: a hub that runs short gets its own truck. The construction takes less than 0.03 s on every instance.

**Iterated local search.** Starting from the greedy plan, the ILS (Lourenço et al., 2003) repeats: a variable neighbourhood descent (Mladenović and Hansen, 1997) with 2-opt and swap moves, best improvement; a perturbation that removes 10 % of the customers at random and reinserts each at its cheapest feasible place; acceptance of the new plan if it costs less than 1.02 times the best one found. It stops after 60 s. Each candidate passes the same feasibility checks as the construction. We chose the two neighbourhoods by testing 20 configurations on all instances: 2-opt + swap had the lowest mean cost over 5 seeds (0.29 % above the best mean per instance; 2-opt + Or-opt 0.39 %).

**Robust timing.** Our solvers let every van leave as late as possible, so that drivers never wait. The cost does not depend on departure times, but late departures put many arrivals exactly at the closing time of a window. A final step keeps every route as it is (same customers, same order, same trucks, hence the same cost) and moves each van's departure up to 30 min earlier (a margin chosen in Section 4), if the hub's stock, the shift limit and all windows still allow it.

**Validation.** Every plan is written in the course format and checked by the course validator. All 20 plans (greedy and ILS, ten instances) are accepted with 0 violations. We also check two things the validator does not: truck capacity and stock quantities at the hubs.

# 4. Design choices and sensitivity

Each parameter of the method was a choice between alternatives. We tested every choice that the results depend on (src/sensitivity.py, full tables in solutions/sensitivity.md); Table 2 summarises them.

**Is a local search enough, or do we need the ILS?** The simplest alternative to the ILS is to run the same local search once from the greedy plan and stop at the first local optimum. It saves only 2 % over the greedy plan (41 924.80 € against 42 794.80 € a day over the ten instances), and still costs 6.9 % more than the ILS (Figure 1a). On the medium instance it reaches 3 200.40 €, 26 % *above* the legacy plan: without the perturbation and acceptance steps of the ILS, the first argument we make to Titan, a plan that is both feasible and cheaper than today's, would not hold.

**Time limit (60 s).** In the search logs of the best runs, after 30 s every instance is within 1 % of its final cost, except the medium one (3.9 %), whose best plan was found between 30 and 60 s. Beyond 60 s the gain is small compared with running several seeds, which takes no extra waiting time if the seeds run in parallel; a plan in one minute also fits a morning re-planning.

**Number of seeds (5).** The spread between seeds is the main source of uncertainty: 13 % on the medium instance, at most 2 % elsewhere. Five seeds in parallel take one minute and let us report a worst case, not only a best case.

**Acceptance tolerance (1.02) and share of customers removed (10 %).** We ran four tolerances and three removal shares on four instances (3 seeds × 30 s each). The medium instance is bimodal, its runs end either near 2 500 € or near 2 830 €, whatever the parameters, so we judge on the three other instances. There, tolerances from 1.00 to 1.02 lie within 0.4 % of each other (1.01 is best), while 1.05 is 1.2 % worse: accepting plans 5 % above the best lets the search drift away. Removing 5 % of the customers is 1.3 % worse (the perturbation is too small to leave a local optimum); 10 % and 20 % are equivalent. Our values lie in the flat region, so the results do not depend on a lucky parameter choice. A larger test could justify 1.01, for a gain below 0.5 %.

**Safety margin of robust timing (30 min) and delay test (20 %).** With the solver's latest departures, only 58 % of the customers are on time even when van legs take just 10 % longer: 192 of the 458 customers have almost no margin left (Figure 1b). A 15 min margin protects everybody at +10 %, but 2 customers are late at +20 % and 32 at +40 % (93 % on time). A 30 min margin keeps everybody on time up to +20 %, and 99 % at +30 % and +40 % (2 and 4 customers late), for 13.8 driver hours of waiting over the ten instances. A 45 or 60 min margin adds 9 to 20 more hours of waiting to save 2 customers at +40 %; the 2 customers late at +30 % stay late whatever the margin, because their van cannot leave earlier (stock or shift limit). We therefore chose 30 min. The conclusion of Section 6.3 holds for every delay from 10 % to 40 %, so it does not depend on the 20 % we report.

Table: **Table 2.** Design choices, the alternatives tested and the evidence.

| Choice | Alternatives tested | Evidence |
|---|---|---|
| ILS | greedy only; greedy + one local search | local search alone: +6.9 % cost, and dearer than legacy on medium |
| 2-opt + swap, best improvement | 20 pairs of 5 neighbourhoods × first / best | lowest mean cost over 5 seeds (Section 3) |
| 60 s per run | 1 to 60 s (search logs) | within 1 % after 30 s except medium |
| 5 seeds, report the worst | 1 seed | seed spread 13 % on medium |
| tolerance 1.02 | 1.00, 1.01, 1.05 | 1.00–1.02 within 0.4 %; 1.05 +1.2 % |
| remove 10 % | 5 %, 20 % | 5 %: +1.3 %; 20 %: same as 10 % |
| margin 30 min | 0, 15, 45, 60 min | all on time up to +20 %, ≥ 99 % up to +40 %; 13.8 h waiting |
| smallest data correction | discard the faulty instances | keeps 4 instances usable; changes listed in each file |

![**Figure 1.** (a) Cost of the greedy plan and of a single local search, above the best ILS plan. (b) Customers on time when every van leg takes 10 % to 40 % longer, for safety margins of 0 to 60 min (same routes and cost on every line; 458 customers).](../figures/fig8_design_choices.png)

# 5. Which indicators, and why

A planner at Titan does not ask for a mean cost over random seeds; they ask whether the plan can be run tomorrow morning, what it costs, how much of that is guaranteed, and what happens when the day does not go as planned. We therefore report the following indicators, each tied to a finding of this case.

Table: **Table 3.** The indicators we report, and why.

| Indicator | Question of the planner | Why this one for Titan |
|---|---|---|
| Violations, customers on time | Can the plan be run as it is? | The legacy plan cannot (27 violations). A cheaper plan that has to be corrected by hand saves nothing. |
| Daily cost and cost per delivery | What does a day cost? | The objective of the case; the cost per delivery compares instances of different sizes. |
| Saving in the **worst** of 5 runs | What saving can I count on? | The ILS is random. The worst run is the saving the company gets even when the search is unlucky; a mean would hide this. |
| Gap to the lower bound | Is there still much to gain? | Without an exact solver, the bound limits how far we can be from the optimum. |
| On time if every van leg takes 20 % longer | Will the plan survive traffic? | The cost model does not value safety margins, so an optimiser removes them; we measure what it gives up. |
| Daily price of the Group 1 rules | What does the hub agreement cost? | The rules are a business choice, not a physical limit; the company should know their price when it renegotiates. |

We did not use distance alone (the cost is charged on driving time, not on kilometres), nor comparisons with published benchmark results (Titan's instances are its own; no published results exist for them).

# 6. Results

All results use the cost method V2. Instances 05, 07, 08 and 09 are our corrected versions (marked *). ILS: 5 seeds (0 to 4), 60 s each.

## 6.1 Against the legacy plan

Table: **Table 4.** Legacy plan against our plans, medium instance (35 customers, 3 hubs).

| Indicator | Legacy | Our greedy | Our ILS |
|---|---|---|---|
| Violations | 27 | **0** | **0** |
| Customers served on time | 80 % | 100 % | **100 %** |
| Vans leaving before their goods arrive | 13 | 0 | 0 |
| Van shifts over 8 h | 4 | 0 | 0 |
| Truck load / capacity | 178 % | 59 % | 89 % |
| Customers with ≥ 30 min margin | 74 % | 91 % | **97 %** |
| Daily cost (€) | 2 541.20 | 3 294.00 | **2 502.80** |
| Cost per delivery (€) | 72.61 | 94.11 | **71.51** |
| Truck / van routes | 1 / 13 | 3 / 12 | **2 / 10** |
| Driving hours | 26.8 | 32.7 | **23.6** |
| Kilometres | 787 | 1 030 | **751** |

Our ILS plan is the only one of the three that is both feasible and cheaper than the legacy plan (Figure 2). The greedy plan is feasible but costs 30 % more than the legacy plan; the ILS removes that extra cost and goes 1.5 % below the legacy cost, while also respecting the windows, the shifts, the truck capacity and the stock at the hubs, which the legacy plan does not. It needs one truck more than the legacy plan (whose single truck is overloaded) but three vans fewer, and drives 3.2 fewer hours a day. The cost is at most 23.2 % above the optimum (lower bound 2 031.50 €).

![**Figure 2.** Medium instance: (a) legacy plan, (b) greedy, (c) ILS. Thick grey lines: truck routes; colours: van routes of each hub.](../figures/fig1_routes_medium.png)

## 6.2 Cost on every instance

Table: **Table 5.** Daily cost on all instances (€). Saved = 1 − ILS / greedy. Gap = (ILS best − lower bound) / lower bound.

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

Over the ten instances, the ILS saves 3 573 € per day against the construction, and 2 887 € even if every instance gets its least lucky run (Figure 3a). On every instance except the medium one, the worst run is at most 2 % above the best; the medium instance varies much (2 502.80 € to 2 828.00 €), so for it we recommend running several seeds and keeping the best, which takes 60 s per seed and can run in parallel. The remaining gap to the lower bound (4 % to 25 %) is an upper limit: the bound ignores the routing structure, so the true distance to the optimum is smaller. Fixed costs are 56 % to 74 % of the bill, which is why the ILS gains most by removing whole routes (Table 4: one truck and two vans fewer than the greedy plan on the medium instance).

![**Figure 3.** (a) Cost saved against the greedy plan, best and worst of 5 ILS runs. (b) Customers still on time if every van leg takes 20 % longer, with the solver's latest departures and after robust timing (same routes, same cost).](../figures/fig6_business_value.png)

## 6.3 Reliability under delays

With the latest-departure schedule of the solver, many arrivals fall exactly on the closing time of a window. If every van leg takes 20 % longer, 193 of the 458 customers would be served late (Figure 3b). After robust timing, the same routes at the same cost keep **all 458 customers on time** under the same delay, and 96 % to 100 % of the customers of each instance get at least 30 min of margin. The price is 13.8 driver hours of waiting in total over the ten instances, which the cost model does not charge; Titan can lower the 30 min target if waiting time is paid. (In this test the vans still leave at the planned time; truck delays are not simulated.)

## 6.4 The price of the Group 1 hub rules

The Group 1 rules are a business agreement, not a physical limit. To measure their price we ran the same ILS (5 seeds, 60 s) with the two rules switched off and compared the best plans (Figure 4; plans without the rules are not valid submissions and serve only this comparison). On six of the nine instances with several hubs the price is zero or within ±12 € a day: the cheapest plans already respect the rules. Where the rules do cost money, the plans without them use fewer than 2 van routes per hub (2 vans for 2 hubs on the small instance, 18 vans for 18 hubs on the micro-hub network), so the price comes from the minimum of *2 van routes per hub*, and it grows with the number of hubs: 175 € a day (18 %) on the small instance, and 1 592 € a day (30 %) on the micro-hub network, where the rule forces 36 van routes although 18 suffice to serve every customer. In total the rules cost 1 844 € a day over the nine instances, 86 % of it on the micro-hub network.

![**Figure 4.** Extra daily cost caused by the two Group 1 rules (at least 2 van routes per hub, at most ⌈t/2⌉ per hub): best of 5 ILS runs with the rules minus best of 5 runs without them.](../figures/fig7_price_of_rules.png)

## 6.5 Speed

The construction takes less than 0.03 s on every instance and the ILS stops at 60 s (Section 4), during which it makes about 10 000 iterations on the medium instance and 2 000 on the largest. A full day's plan is thus ready within one minute, which also lets the planner re-plan in the morning when orders change, or compare scenarios (another hub agreement, another fleet) during a meeting.

# 7. Limitations

The local search compares van costs only; the truck plan is rebuilt for the acceptance test. A move that sends a customer to another hub can therefore look good but require an extra truck, which is why we left the relocate move out (on instance 06 it adds a truck). The lower bounds are weak, so the gap overstates the distance to the optimum. The delay test changes van travel times only. Four instances were corrected by us; their results depend on these corrections.

# 8. Recommendation to Titan Freight

1. Replace the legacy plan: ours is executable as written (0 violations on all instances) and cheaper (−1.5 % on the medium instance, where the legacy plan is not even feasible).
2. Run the ILS for 60 s with several seeds in parallel and keep the best plan; this secures the worst-case saving of Table 5 (7 % over all instances against the construction).
3. Keep robust timing switched on: it costs nothing in the cost model and protects every customer against a 20 % slowdown.
4. Keep the hub agreement for networks with few hubs, where it costs almost nothing, but renegotiate the minimum of two vans per hub for micro-hub networks: there it costs about 1 600 € a day (Section 6.4).
5. Keep the data checks: they found four corrupted order files, including an order of 10 million packages, before any plan was made.

# References

Cuda, R., Guastaroba, G., and Speranza, M. G. (2015). A survey on two-echelon routing problems. *Computers & Operations Research*, 55, 185–199.

Lourenço, H. R., Martin, O. C., and Stützle, T. (2003). Iterated local search. In F. Glover and G. A. Kochenberger (Eds.), *Handbook of Metaheuristics* (pp. 320–353). Kluwer.

Mladenović, N., and Hansen, P. (1997). Variable neighborhood search. *Computers & Operations Research*, 24(11), 1097–1100.

Perboli, G., Tadei, R., and Vigo, D. (2011). The two-echelon capacitated vehicle routing problem: models and math-based heuristics. *Transportation Science*, 45(3), 364–380.

# Appendix: reproducing the results

The code is in `src/` (Python 3; matplotlib only for the figures). `README.md` lists every script and `CODE_GUIDE.md` maps each function to the constraints of the model.

```
python3 src/run_all.py           # greedy plans, all instances
python3 src/run_ils_all.py       # ILS, 5 seeds x 60 s (about 7 min)
python3 src/retime.py            # robust timing (same cost)
python3 src/price_of_rules.py    # Group 1 what-if (about 7 min)
python3 src/business_metrics.py  # all indicators of this paper
python3 src/sensitivity.py --ils-params  # Section 4 (about 5 min)
python3 src/make_figures.py      # figures
```
