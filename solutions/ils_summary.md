# ILS results

5 seeds (0, 1, 2, 3, 4), 60 s per run, 8 runs at a time. Instances 05, 07, 08 and 09 are our cleaned versions (data/cleaned/). Gap = (best - lower bound) / lower bound, with the simple lower bound of instance_tools.py. The best run of each instance is saved as solutions/<instance>_ils.json.

| Instance | Greedy (EUR) | ILS mean (EUR) | ILS best (EUR) | ILS worst (EUR) | Best seed | Truck / van routes | Lower bound (EUR) | Gap (best) | Mean iterations | Validator |
|---|---|---|---|---|---|---|---|---|---|---|
| 01_toy_2pl | 494.00 | 494.00 | 494.00 | 494.00 | 0 | 1 / 1 | 476.00 | 3.8 % | 1553130 | OK |
| 02_small_easy_8pl | 1029.00 | 959.40 | 959.40 | 959.40 | 0 | 1 / 4 | 826.60 | 16.1 % | 193324 | OK |
| 03_medium_35pl | 3294.00 | 2599.74 | 2502.80 | 2828.00 | 1 | 2 / 10 | 1809.20 | 38.3 % | 10330 | OK |
| 04_district_50pl | 3720.60 | 3333.40 | 3333.40 | 3333.40 | 0 | 3 / 18 | 2840.20 | 17.4 % | 4015 | OK |
| 05_suburban_52pl_clean | 4632.80 | 4214.40 | 4214.40 | 4214.40 | 0 | 4 / 21 | 3539.60 | 19.1 % | 3123 | OK |
| 06_micro_hubs_18ds | 5363.40 | 5272.24 | 5257.40 | 5312.40 | 1 | 3 / 36 | 4333.80 | 21.3 % | 3936 | OK |
| 07_regional_58pl_clean | 5938.00 | 5858.72 | 5820.00 | 5890.00 | 3 | 5 / 28 | 4656.80 | 25.0 % | 2768 | OK |
| 08_legacy_crm_60pl_clean | 4772.80 | 4573.30 | 4544.80 | 4636.90 | 2 | 4 / 20 | 3657.40 | 24.3 % | 2044 | OK |
| 09_urban_64pl_clean | 5476.70 | 5032.36 | 5001.00 | 5053.60 | 0 | 5 / 24 | 4303.20 | 16.2 % | 2172 | OK |
| 10_metropolis_75pl | 8073.50 | 7138.80 | 7094.60 | 7185.60 | 3 | 6 / 34 | 5950.40 | 19.2 % | 2004 | OK |
