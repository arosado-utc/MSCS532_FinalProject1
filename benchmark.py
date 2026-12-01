"""benchmark.py - Measure the naive runner against the cached runner.

Both runners execute the same workload program on the same machine
and must produce the same result. The benchmark sweeps the loop
limit and records, for each limit, the exact decode count and the
wall time for each runner, plus the speedup of the cached runner
over the naive one. The results are written to
results/cache_sweep.csv.

Usage:

    python3 benchmark.py
"""

import csv
import os
import time

import cached_runner
import naive_runner
import vm

LIMITS = [2000, 20_000, 200_000, 1_000_000, 2_000_000]
REPEATS = 3
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results", "cache_sweep.csv")


def time_runner(run, prog):
    """Run the workload REPEATS times, return (best seconds, decodes)."""
    best = float("inf")
    decodes = 0
    for _ in range(REPEATS):
        counter = [0]
        start = time.perf_counter()
        result = run(prog, counter)
        elapsed = time.perf_counter() - start
        assert result == 0, f"bad result {result}"
        best = min(best, elapsed)
        decodes = counter[0]
    return best, decodes


def main():
    rows = []
    for limit in LIMITS:
        prog = vm.build_program(limit)
        assert vm.reference_run(limit) == 0
        naive_time, naive_decodes = time_runner(naive_runner.run, prog)
        cached_time, cached_decodes = time_runner(cached_runner.run, prog)
        speedup = naive_time / cached_time
        rows.append({
            "limit": limit,
            "fetches": 15 * limit - 7,
            "naive_decodes": naive_decodes,
            "cached_decodes": cached_decodes,
            "naive_time_ms": round(naive_time * 1000, 2),
            "cached_time_ms": round(cached_time * 1000, 2),
            "speedup": round(speedup, 2),
        })
        print(f"limit {limit:>9,}  "
              f"naive {naive_time * 1000:9.2f} ms  "
              f"cached {cached_time * 1000:8.2f} ms  "
              f"speedup {speedup:5.2f}x  "
              f"decodes {naive_decodes:,} vs {cached_decodes}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
