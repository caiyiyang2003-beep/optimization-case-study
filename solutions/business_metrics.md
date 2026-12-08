# Business indicators (Titan Freight)

Written by src/business_metrics.py. Cost method V2. Instances marked * are our cleaned versions.

## 1. Legacy plan against our plans (03 medium, 35 customers)

| Indicator | Legacy | Greedy | ILS |
|---|---|---|---|
| Violations (validator, + truck overload for legacy) | 27 | 0 | 0 |
| Customers served on time | 80 % | 100 % | 100 % |
| Customers with >= 30 min margin | 74 % | 91 % | 97 % |
| Vans leaving before their goods arrive | 13 | 0 | 0 |
| Van shifts over 8 h | 4 | 0 | 0 |
| Truck load / capacity | 178 % | 59 % | 89 % |
| Daily cost (EUR) | 2 541.20 | 3 294.00 | 2 502.80 |
| Cost per delivery (EUR) | 72.61 | 94.11 | 71.51 |
| Truck / van routes | 1 / 13 | 3 / 12 | 2 / 10 |
| Kilometres | 787 | 1030 | 751 |
| Driving hours | 26.8 | 32.7 | 23.6 |

## 2. Cost of our plans on every instance

Greedy and ILS daily cost; ILS best and worst of 5 seeds (60 s each). Saved = 1 - ILS / greedy: the worst seed is the saving the company gets even with the least lucky run. EUR / delivery and the vehicle columns are for the best ILS plan.

| Instance | Customers | Violations | Greedy (EUR) | ILS best (EUR) | ILS worst (EUR) | Saved (best) | Saved (worst) | EUR / delivery | Trucks / vans | Fixed-cost share | Van fill | Truck fill |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 toy | 2 | 0 | 494.00 | 494.00 | 494.00 | 0 % | 0 % | 247.00 | 1 / 1 | 74 % | 69 % | 13 % |
| 02 small | 8 | 0 | 1 029.00 | 959.40 | 959.40 | 7 % | 7 % | 119.92 | 1 / 4 | 65 % | 32 % | 24 % |
| 03 medium | 35 | 0 | 3 294.00 | 2 502.80 | 2 828.00 | 24 % | 14 % | 71.51 | 2 / 10 | 56 % | 96 % | 89 % |
| 04 district | 50 | 0 | 3 720.60 | 3 333.40 | 3 333.40 | 10 % | 10 % | 66.67 | 3 / 18 | 71 % | 87 % | 97 % |
| 05 suburban* | 52 | 0 | 4 632.80 | 4 214.40 | 4 214.40 | 9 % | 9 % | 81.05 | 4 / 21 | 69 % | 87 % | 85 % |
| 06 micro-hubs | 54 | 0 | 5 363.40 | 5 257.40 | 5 312.40 | 2 % | 1 % | 97.36 | 3 / 36 | 74 % | 44 % | 98 % |
| 07 regional* | 58 | 0 | 5 938.00 | 5 820.00 | 5 890.00 | 2 % | 1 % | 100.34 | 5 / 28 | 65 % | 85 % | 88 % |
| 08 legacy CRM* | 60 | 0 | 4 772.80 | 4 544.80 | 4 636.90 | 5 % | 3 % | 75.75 | 4 / 20 | 62 % | 95 % | 88 % |
| 09 urban* | 64 | 0 | 5 476.70 | 5 001.00 | 5 053.60 | 9 % | 8 % | 78.14 | 5 / 24 | 69 % | 92 % | 82 % |
| 10 metropolis | 75 | 0 | 8 073.50 | 7 094.60 | 7 185.60 | 12 % | 11 % | 94.59 | 6 / 34 | 64 % | 92 % | 97 % |

All 10 instances together (458 customers): greedy 42 794.80 EUR per day, ILS 39 221.80 EUR (best seed), 39 907.70 EUR (worst seed): 8 % and 7 % saved.

## 3. Reliability: robust timing (src/retime.py)

Before = every van leaves as late as possible (the solver's schedule). After = departures moved up to 30 min earlier by retime.py; same routes, same cost. Stress test: every van leg takes 20 % longer and vans leave at the planned time (truck delays are not simulated). Extra waiting = driver hours added by the earlier departures (not charged in the cost model).

| Instance | >= 30 min margin, before | >= 30 min margin, after | On time at +20 %, before | On time at +20 %, after | Min margin after (min) | Extra waiting (h) |
|---|---|---|---|---|---|---|
| 01 toy | 0 % | 100 % | 50 % | 100 % | 30 | 0.0 |
| 02 small | 50 % | 100 % | 100 % | 100 % | 50 | 0.0 |
| 03 medium | 66 % | 97 % | 71 % | 100 % | 11 | 4.5 |
| 04 district | 56 % | 100 % | 64 % | 100 % | 30 | 0.9 |
| 05 suburban* | 48 % | 96 % | 60 % | 100 % | 6 | 0.6 |
| 06 micro-hubs | 9 % | 100 % | 33 % | 100 % | 30 | 0.0 |
| 07 regional* | 19 % | 97 % | 52 % | 100 % | 4 | 0.5 |
| 08 legacy CRM* | 47 % | 98 % | 67 % | 100 % | 14 | 0.3 |
| 09 urban* | 59 % | 97 % | 62 % | 100 % | 25 | 1.7 |
| 10 metropolis | 49 % | 100 % | 53 % | 100 % | 30 | 5.3 |

All instances: customers late at +20 % travel time: 193 of 458 before, 0 after; 13.8 driver hours of waiting added in total.

## 4. What the Group 1 hub rules cost per day

Same ILS (5 seeds x 60 s, best run) with and without the two Group 1 rules (>= 2 van routes per hub, <= ceil(t/2) per hub). Plans without the rules are not valid submissions; they only measure the price of the agreement. A negative price means the search did better with the rules (the 60 s search is not exact).

| Instance | With rules (EUR) | Without rules (EUR) | Price per day (EUR) | Price (%) | Trucks / vans without rules |
|---|---|---|---|---|---|
| 02 small | 959.40 | 784.60 | 174.80 | 18 % | 1 / 2 |
| 03 medium | 2 502.80 | 2 502.80 | 0.00 | 0 % | 2 / 10 |
| 04 district | 3 333.40 | 3 333.40 | 0.00 | 0 % | 3 / 18 |
| 05 suburban* | 4 214.40 | 4 144.80 | 69.60 | 2 % | 4 / 21 |
| 06 micro-hubs | 5 257.40 | 3 665.30 | 1 592.10 | 30 % | 3 / 18 |
| 07 regional* | 5 820.00 | 5 820.00 | 0.00 | 0 % | 5 / 28 |
| 08 legacy CRM* | 4 544.80 | 4 533.40 | 11.40 | 0 % | 4 / 20 |
| 09 urban* | 5 001.00 | 5 001.00 | 0.00 | 0 % | 5 / 24 |
| 10 metropolis | 7 094.60 | 7 098.20 | -3.60 | -0 % | 6 / 34 |
