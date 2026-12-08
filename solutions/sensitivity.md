# Sensitivity tests

Written by src/sensitivity.py.

## A. Greedy, greedy + local search, ILS (EUR per day)

Local search = the VND of our ILS (2-opt + swap, best improvement) run once from the greedy plan until no move improves it. Last column: how much more the local-search plan costs than the best ILS plan.

| Instance | Greedy | Greedy + local search | ILS best | ILS worst | Local search vs ILS |
|---|---|---|---|---|---|
| 01 toy | 494.00 | 494.00 | 494.00 | 494.00 | 0.0 % |
| 02 small | 1 029.00 | 1 024.20 | 959.40 | 959.40 | 6.8 % |
| 03 medium | 3 294.00 | 3 200.40 | 2 502.80 | 2 828.00 | 27.9 % |
| 04 district | 3 720.60 | 3 579.00 | 3 333.40 | 3 333.40 | 7.4 % |
| 05 suburban* | 4 632.80 | 4 599.20 | 4 214.40 | 4 214.40 | 9.1 % |
| 06 micro-hubs | 5 363.40 | 5 350.20 | 5 257.40 | 5 312.40 | 1.8 % |
| 07 regional* | 5 938.00 | 5 902.00 | 5 820.00 | 5 890.00 | 1.4 % |
| 08 legacy CRM* | 4 772.80 | 4 712.20 | 4 544.80 | 4 636.90 | 3.7 % |
| 09 urban* | 5 476.70 | 5 329.70 | 5 001.00 | 5 053.60 | 6.6 % |
| 10 metropolis | 8 073.50 | 7 733.90 | 7 094.60 | 7 185.60 | 9.0 % |
| **All** | 42 794.80 | 41 924.80 | 39 221.80 | 39 907.70 | 6.9 % |

## B. Time limit: best cost after t seconds, above the final cost of the run

From the search log of the best of the 5 runs (solutions/*_ils_progress.csv).

| Instance | 1 s | 5 s | 10 s | 20 s | 30 s | 60 s |
|---|---|---|---|---|---|---|
| 01 toy | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| 02 small | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| 03 medium | 7.0 % | 4.1 % | 3.9 % | 3.9 % | 3.9 % | 0.0 % |
| 04 district | 6.2 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| 05 suburban* | 2.7 % | 0.2 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| 06 micro-hubs | 1.1 % | 1.0 % | 1.0 % | 1.0 % | 0.1 % | 0.0 % |
| 07 regional* | 1.2 % | 1.2 % | 1.2 % | 0.0 % | 0.0 % | 0.0 % |
| 08 legacy CRM* | 2.9 % | 2.9 % | 2.0 % | 0.4 % | 0.4 % | 0.0 % |
| 09 urban* | 6.6 % | 5.3 % | 4.3 % | 1.7 % | 0.9 % | 0.0 % |
| 10 metropolis | 5.5 % | 2.4 % | 2.4 % | 0.1 % | 0.1 % | 0.0 % |

## C. Safety margin of robust timing, against delays (all 10 instances, 458 customers)

Share of customers on time if every van leg takes 10 % to 40 % longer (vans leave at the planned time), and driver hours of waiting added by the earlier departures. Same routes, same cost on every line.

| Margin target | +10 % | +20 % | +30 % | +40 % | Waiting added (h) |
|---|---|---|---|---|---|
| 0 min (solver) | 58 % | 58 % | 57 % | 57 % | 0.0 |
| 15 min | 100 % | 100 % | 97 % | 93 % | 6.5 |
| 30 min | 100 % | 100 % | 100 % | 99 % | 13.8 |
| 45 min | 100 % | 100 % | 100 % | 100 % | 23.1 |
| 60 min | 100 % | 100 % | 100 % | 100 % | 34.1 |

## D. ILS parameters: acceptance tolerance and share of customers removed

Mean cost (EUR) over 3 seeds, 30 s per run. Last column: mean gap to the best configuration of each instance (lower is better).

| Tolerance | Removed | 03_medium_35pl | 06_micro_hubs_18ds | 09_urban_64pl_clean | 10_metropolis_75pl | Mean gap |
|---|---|---|---|---|---|---|
| 1.00 | 10 % | 2545.47 | 5275.73 | 5059.27 | 7138.33 | 0.28 % |
| 1.01 | 10 % | 2632.33 | 5262.60 | 5034.67 | 7114.40 | 0.86 % |
| 1.02 | 10 % | 2664.07 | 5264.20 | 5037.00 | 7191.00 | 1.46 % |
| 1.05 | 10 % | 2544.33 | 5264.20 | 5081.73 | 7300.77 | 0.90 % |
| 1.02 | 5 % | 2844.60 | 5312.40 | 5112.40 | 7205.73 | 3.89 % |
| 1.02 | 20 % | 2599.27 | 5273.30 | 5040.93 | 7183.67 | 0.87 % |
