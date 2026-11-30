# Final Project 1 - Caching in a Bytecode Runner

This repository holds the implementation for the Final Project Part
1 report, which studies the caching optimization technique from
"An Empirical Study of High Performance Computing (HPC)
Performance Bugs" (Azad et al., 2023) and measures it on a small
prototype.

The prototype is a small stack-based bytecode machine with two
runners. The naive runner re-translates the basic block on every
fetch, which repeats an expensive operation that does not change.
The cached runner translates each block once and keeps it in a
dictionary, so later fetches are lookups. The benchmark runs both
runners over a sweep of loop limits and records the exact decode
count and the wall time for each.

## Files

- `vm.py` - the bytecode machine, the workload builder, the block
  translator, and a plain Python reference for the workload
- `naive_runner.py` - the runner without a translation cache
- `cached_runner.py` - the runner with a block translation cache
- `benchmark.py` - the sweep, writes `results/cache_sweep.csv`
- `plots.py` - the report figures, writes `plots/fig*.png`

## Run

```bash
python3 benchmark.py
python3 plots.py
```

Both runners must produce the same final value (0) on every limit,
which the benchmark asserts on every run.
