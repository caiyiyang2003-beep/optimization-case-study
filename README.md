# Two-echelon delivery – Group 1 (team1)

Notes for the group. This file is not part of what we hand in.

- Lab: https://albanderrien.fr/cours/most/lab/ – Group 1 rules: https://albanderrien.fr/cours/most/groupes/groupe-1/
- **The paper we hand in: [report/paper/paper.pdf](report/paper/paper.pdf)** (source `report/paper/paper.md`).
- The long report is our Google Doc: Summary, 1 Legacy audit, 2 Operational constraints, 3 Mathematical
  model, 4 Instances and data cleaning, 5 Algorithms and results, Appendix A Questions to the instructor. [math_model.md](math_model.md) is a
  local copy of the model; if they disagree, the Doc wins.
- [CODE_GUIDE.md](CODE_GUIDE.md) (in Chinese) explains how the code maps to the model, with the toy
  instance worked by hand.

## How to run

Python 3. No packages are needed, except matplotlib for the route maps.

```bash
# 1. greedy (nearest neighbour) on all 10 instances -> solutions/*_greedy.json, solutions/summary.md
python3 src/run_all.py

# 2. ILS on all 10 instances, 5 seeds x 60 s -> solutions/*_ils.json, solutions/ils_summary.md (about 7 min)
python3 src/run_ils_all.py

# 3. robust timing: van departures up to 30 min earlier, same routes and cost (rewrites the solutions)
python3 src/retime.py

# 4. Group 1 what-if (rules switched off, about 7 min) and business indicators -> solutions/business_metrics.md
python3 src/price_of_rules.py
python3 src/business_metrics.py

# sensitivity tests behind the design choices (Section 4 of the paper) -> solutions/sensitivity.md
python3 src/sensitivity.py --ils-params

# 5. route maps -> solutions/plots/ (one per solution, plus greedy vs ILS side by side)
python3 src/plot_solution.py

# 6. figures (PNG + PDF) -> report/figures/, then the paper -> report/paper/paper.pdf and paper.docx
python3 src/make_figures.py
sh report/paper/build.sh

# audit of the legacy solution (evidence for the Doc)
python3 src/audit_legacy.py

# one instance only: set INSTANCE at the top of src/greedy_nn.py and run it (checked by the validator)
python3 src/greedy_nn.py
python3 src/ils.py -i data/instances/instance_03_medium_35pl.json -o solutions/03_medium_35pl_ils.json --time-limit 60 --seed 1

# check any solution with the course validator
python3 scripts/evaluate_solution.py --instance data/instances/instance_03_medium_35pl.json --solution solutions/03_medium_35pl_ils.json
```

An ILS run gives the same result for the same seed only if it gets the same number of iterations, so
on a busy or slower computer it can differ.

**Cost method "version 2" (official).** A route costs its fixed cost (280 € truck, 85 € van) plus its
driving time from `duration_matrix_min`, at 1.30 €/min for a truck and 0.60 €/min for a van. Service
and waiting time are not charged. A solution must contain `"version": "2"` at its root, otherwise the
validator falls back to version 1 (Euclidean km × €/km). Our solutions include it.

## Files

| File | Content |
|---|---|
| `src/instance_tools.py` | Reads an instance, rejects broken data, travel times, lower bounds (cost and km) |
| `src/greedy_nn.py` | Greedy solver (nearest neighbour), writes the submission format |
| `src/ils.py` | Iterated local search (metaheuristic), starts from the greedy solution |
| `src/run_all.py` | Greedy on every instance, checked by the validator → `solutions/summary.md` |
| `src/run_ils_all.py` | ILS on every instance with several seeds → `solutions/ils_summary.md` |
| `src/tune_vnd.py` | Experiment that chose the ILS neighbourhoods → `solutions/vnd_comparison.md` |
| `src/plot_solution.py` | Route maps → `solutions/plots/` (PNG + PDF, same style as the report) |
| `src/retime.py` | Robust timing: van departures moved up to 30 min earlier, same routes and cost |
| `src/business_metrics.py` | Indicators for the company (on time, cost per delivery, worst-seed saving, delay test) → `solutions/business_metrics.md` |
| `src/sensitivity.py` | Tests of the design choices: local search vs ILS, time limit, ILS parameters, safety margin → `solutions/sensitivity.md` |
| `src/price_of_rules.py` | What-if: ILS without the Group 1 rules → `solutions/price_of_rules.csv` |
| `src/make_figures.py` | The figures of the paper and the report → `report/figures/` |
| `report/paper/` | The paper: `paper.md` (source), `build.sh`, `paper.pdf`, `paper.docx` |
| `src/audit_legacy.py` | Evidence for the root-cause analysis of the legacy solution |
| `src/clean_instances.py` | Cleaned copies of the broken instances 05, 07, 08, 09 → `data/cleaned/` |
| `scripts/` | From the course: `evaluate_solution.py` (validator, do not modify), `load_data.py`, `plot_instance.py`. `validator_server.py` actually contains the HTML of the course page and cannot be run |
| `data/instances/` | The 10 instances from the course website (downloaded 2026-11-03) |
| `data/cleaned/` | Our cleaned 05, 07, 08, 09 (each file lists its changes in `metadata.cleaning_log`) |
| `data/medium_35pl/` etc. | First versions of 3 instances, the legacy solution and its classified violations |
| `solutions/` | Our solutions (team name and API key filled in), search logs `*_progress.csv`, tables, plots |

## Method

Everything is read from the JSON file; nothing is tuned for a particular instance. "Closest" always
means the shortest driving time in the duration matrix, the quantity the cost uses. Every route gets
its own vehicle: `max_available` is only indicative (instructor's reply).

**Greedy (`greedy_nn.py`)**
1. Vans, nearest neighbour: a van starts at the closest feasible (hub, customer) pair and keeps driving
   to the closest customer that still fits (capacity with pickups, time windows, 480 min); then the next
   van starts. A van only has to arrive before a window closes (instructor's reply).
2. Group 1 repair: at least 2 van routes per hub, at most ceil(t/2) of the t van routes. While a rule is
   broken, take one customer out of a route and serve it with its own van from a hub that needs one,
   choosing the cheapest such move.
3. Trucks: full direct trucks for demand above 350, the rest by nearest neighbour from the DP.
4. Stock check (model 29–33): at every van departure, the goods unloaded so far at its hub must cover
   all vans gone so far; a hub that runs short gets its own truck.

**ILS (`ils.py`)**: greedy solution → VND (2-opt + swap, best improvement) → remove 10 % of the
customers at random and reinsert each at its cheapest feasible place → accept if cost < 1.02 × best →
repeat until the time limit. Every solution it looks at passes the same feasibility checks as the
greedy. The neighbourhoods were chosen with `tune_vnd.py`: over 5 seeds, 2-opt + swap has the best mean
cost (0.29 % above the best mean per instance on average), just ahead of 2-opt + Or-opt (0.39 %).

## Results (cost method version 2)

05, 07, 08 and 09 are our cleaned versions (next section). All 20 solutions (greedy and ILS) pass the
validator with 0 violations. ILS: 5 seeds (0–4), 60 s each.

| Instance | Customers / hubs | Greedy (€) | Greedy time | ILS mean (€) | ILS best (€) | ILS worst (€) | Saved (best) | Lower bound (€) | Gap (best) |
|---|---|---|---|---|---|---|---|---|---|
| 01 toy | 2 / 1 | 494.00 | < 0.01 s | 494.00 | 494.00 | 494.00 | 0 % | 476.00 | 3.8 % |
| 02 small | 8 / 2 | 1029.00 | < 0.01 s | 959.40 | 959.40 | 959.40 | 6.8 % | 826.60 | 16.1 % |
| 03 medium | 35 / 3 | 3294.00 | < 0.01 s | 2599.74 | 2502.80 | 2828.00 | 24.0 % | 2031.50* | 23.2 % |
| 04 district | 50 / 3 | 3720.60 | < 0.01 s | 3333.40 | 3333.40 | 3333.40 | 10.4 % | 2840.20 | 17.4 % |
| 05 suburban (cleaned) | 52 / 4 | 4632.80 | 0.01 s | 4214.40 | 4214.40 | 4214.40 | 9.0 % | 3539.60 | 19.1 % |
| 06 micro hubs | 54 / 18 | 5363.40 | 0.03 s | 5272.24 | 5257.40 | 5312.40 | 2.0 % | 4333.80 | 21.3 % |
| 07 regional (cleaned) | 58 / 3 | 5938.00 | 0.01 s | 5858.72 | 5820.00 | 5890.00 | 2.0 % | 4656.80 | 25.0 % |
| 08 legacy CRM (cleaned) | 60 / 3 | 4772.80 | < 0.01 s | 4573.30 | 4544.80 | 4636.90 | 4.8 % | 3657.40 | 24.3 % |
| 09 urban (cleaned) | 64 / 4 | 5476.70 | 0.01 s | 5032.36 | 5001.00 | 5053.60 | 8.7 % | 4303.20 | 16.2 % |
| 10 metropolis | 75 / 3 | 8073.50 | 0.01 s | 7138.80 | 7094.60 | 7185.60 | 12.1 % | 5950.40 | 19.2 % |

Gap = (ILS best − lower bound) / lower bound. The optimum lies between the two, so the real gap to the
optimum is smaller, but we cannot say by how much without an exact solver. The lower bounds are weak
(minimum number of routes, cheapest incoming arc per customer). \* Medium: the bound of the Doc; the
simple bound of the code is 1809.20 € (gap 38.3 %). In 60 s the ILS makes about 10 000 iterations on
medium and 2 000 on metropolis.

Notes:
- Medium varies a lot between seeds (2502.80 to 2828.00 €), the other instances much less.
- Medium against the legacy solution: legacy 2541.20 € with 27 violations, our ILS 2502.80 € with 0;
  in kilometres, legacy 787 km, our ILS 751 km, geometric lower bound 406 km.
- Known limitation: the local search compares van costs only. A move that sends a customer to another
  hub can make the vans cheaper but need an extra truck (CODE_GUIDE.md section 7.5).

## Cleaned instances (our assumptions, allowed by the instructor)

We found no corrected versions of 05, 07, 08 and 09 on the course website or elsewhere. The instructor
allowed us to clean them ourselves; the evaluator accepts a custom instance JSON. `src/clean_instances.py`
makes the smallest change that makes each one usable; the originals are not changed. The solutions'
`instance_id` ends in `_clean`.

| Instance | Problem in the original | Change |
|---|---|---|
| 05 suburban | PL_1 window 07:00–07:30; the earliest possible arrival is 465 (07:45) | PL_1 tw_close 450 → 480 (next half hour) |
| 07 regional | PL_14 orders 74 > van capacity 65, and orders cannot be split | PL_14 demand 74 → 65 (9 packages left out) |
| 08 legacy CRM | PL_18 orders 10 000 000 (the others 15–26) | PL_18 demand → 20, the median of the others |
| 09 urban | invalid JSON: `"demand": 23A` | 23; the total then matches `metadata.total_delivery_demand` (1440) |

## Validator vs our code

The local validator and the online evaluator check the same rules.

| Check | Validator | Our code |
|---|---|---|
| Group 1 rules | at least 2 van routes per hub, at most ceil(t/2) | same |
| Time windows | arrival ≤ tw_close | same |
| `max_available` | not checked | not checked (only indicative) |
| Truck capacity | not checked | checked (stricter) |
| Stock quantity | only "van leaves after the first truck arrives" | quantities checked (stricter) |
