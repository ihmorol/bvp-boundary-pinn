# TB3: accuracy per arm, median (range) over seeds

| Arm | Runs | Accepted | largest relative wall error, after Adam | largest relative wall error, final | largest field relative L2, after Adam | largest field relative L2, final |
|---|---:|---:|---|---|---|---|
| B0 | 5 | 5 | 6.67e+00 (4.98e+00 to 8.55e+00) | 1.17e-02 (4.54e-03 to 2.04e-02) | 6.38e+00 (2.92e+00 to 7.10e+00) | 8.42e-03 (2.42e-03 to 1.13e-02) |
| B1 | 5 | 5 | 4.50e+00 (3.99e+00 to 5.31e+00) | 5.62e-03 (3.18e-04 to 8.62e-03) | 1.58e+00 (1.44e+00 to 2.19e+00) | 2.50e-03 (4.03e-04 to 3.49e-03) |
| B2 | 5 | 5 | 4.43e+00 (1.99e+00 to 5.13e+00) | 2.21e-03 (8.87e-04 to 4.17e-03) | 1.92e+00 (8.56e-01 to 2.00e+00) | 1.20e-03 (5.59e-04 to 2.12e-03) |
| B3 | 5 | 5 | 2.30e+00 (6.21e-01 to 2.96e+00) | 1.21e-03 (5.02e-04 to 2.34e-03) | 1.84e+00 (1.59e+00 to 2.23e+00) | 6.21e-04 (2.56e-04 to 1.18e-03) |

## Paired seeds (rule G6)

Each cell: in how many paired seeds the row arm has the smaller final error than the column arm, out of the seeds both arms have. A claim needs every paired seed.

**largest relative wall error**

| Row beats column | B0 | B1 | B2 | B3 |
|---|---:|---:|---:|---:|
| B0 |  | 1 of 5 | 0 of 5 | 0 of 5 |
| B1 | 4 of 5 |  | 1 of 5 | 1 of 5 |
| B2 | 5 of 5 | 4 of 5 |  | 0 of 5 |
| B3 | 5 of 5 | 4 of 5 | 5 of 5 |  |

**largest field relative L2**

| Row beats column | B0 | B1 | B2 | B3 |
|---|---:|---:|---:|---:|
| B0 |  | 1 of 5 | 0 of 5 | 0 of 5 |
| B1 | 4 of 5 |  | 1 of 5 | 0 of 5 |
| B2 | 5 of 5 | 4 of 5 |  | 0 of 5 |
| B3 | 5 of 5 | 5 of 5 | 5 of 5 |  |
