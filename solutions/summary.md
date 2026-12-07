# Initial solutions (nearest neighbour)

| Instance | Status | Truck routes | Van routes | Cost (EUR) | Lower bound (EUR) | Validator | Note |
|---|---|---|---|---|---|---|---|
| 01_toy_2pl | solved | 1 | 1 | 494.00 | 476.00 | OK |  |
| 02_small_easy_8pl | solved | 1 | 4 | 1029.00 | 826.60 | OK |  |
| 03_medium_35pl | solved | 3 | 12 | 3294.00 | 1809.20 | OK |  |
| 04_district_50pl | solved | 3 | 18 | 3720.60 | 2840.20 | OK |  |
| 05_suburban_52pl | infeasible |  |  |  |  |  | customers ['PL_1'] cannot be served even by a dedicated van |
| 06_micro_hubs_18ds | solved | 3 | 36 | 5363.40 | 4333.80 | OK |  |
| 07_regional_58pl | invalid instance |  |  |  |  |  | PL_14: order of 74 delivered / 0 collected exceeds the van capacity 65, and orders cannot be split |
| 08_legacy_crm_60pl | invalid instance |  |  |  |  |  | PL_18: order of 10000000 delivered / 0 collected exceeds the van capacity 65, and orders cannot be split |
| 09_urban_64pl | invalid instance |  |  |  |  |  | invalid JSON at line 335, column 19: Expecting ',' delimiter -> '"demand": 23A,' |
| 10_metropolis_75pl | solved | 6 | 36 | 8073.50 | 5950.40 | OK |  |
| 05_suburban_52pl_clean | solved | 4 | 25 | 4632.80 | 3539.60 | OK |  |
| 07_regional_58pl_clean | solved | 5 | 29 | 5938.00 | 4656.80 | OK |  |
| 08_legacy_crm_60pl_clean | solved | 4 | 21 | 4772.80 | 3657.40 | OK |  |
| 09_urban_64pl_clean | solved | 5 | 25 | 5476.70 | 4303.20 | OK |  |
