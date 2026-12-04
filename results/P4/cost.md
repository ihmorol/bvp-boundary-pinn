# TX1: cost per arm, median over seeds

| Arm | Runs | Accepted | Device | Runs at once | Wall s | Adam s | Refine s | LM steps | Parameters | Threads | Median wall error | solve_bvp s to the same error |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 5 | 5 | cuda (Tesla T4) | unknown | 2606 | 1091 | 1512 | 260 | 5205 | 1 | 1.17e-02 | 0.159 |
| B1 | 5 | 5 | cuda (Tesla T4) | 2 | 15213 | 10156 | 5145 | 260 | 20820 | 1 | 5.62e-03 | 0.159 |
| B2 | 5 | 5 | cuda (Tesla T4) | 2 | 6527 | 3831 | 2587 | 260 | 5205 | 1 | 2.21e-03 | 0.159 |
| B3 | 5 | 5 | cuda (Tesla T4) | 1, 2 | 6936 | 4060 | 2887 | 260 | 5205 | 1 | 1.21e-03 | 0.159 |

solve_bvp times come from classical_timing.json (median of its repeats, one CPU thread). PINN times are on the device in the Device column. Compare only times measured on the same machine, and say which device each side used. Runs at once: the most runs that trained on the same machine at the same time as a run (schedule.json); with more than 1 the runs shared the CPUs and the GPU, so their times are longer than one run alone takes. Compare times only between runs with the same value.
