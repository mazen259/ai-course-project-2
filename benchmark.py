"""Benchmark every scenario and algorithm using the same engine as the browser."""
import argparse
import csv
import platform
from pathlib import Path
from statistics import median
from dist.search_engine import ALGORITHMS, SCENARIOS, search


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results.csv"))
    parser.add_argument("--repeats", type=int, default=101)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    fields = ["scenario", "algorithm", "solved", "actions", "energy", "expanded",
              "median_ms", "repeats", "python", "plan"]
    with args.output.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fields)
        writer.writeheader()
        for scenario in SCENARIOS:
            for algorithm in ALGORITHMS:
                run = search(scenario, algorithm)  # Untimed warm-up for the benchmark
                times = [search(scenario, algorithm)["ms"] for _ in range(args.repeats)]
                writer.writerow(dict(scenario=scenario, algorithm=algorithm, solved=run["solved"],
                    actions=len(run["actions"]), energy=run["cost"], expanded=run["expanded"],
                    median_ms=f"{median(times):.6f}", repeats=args.repeats,
                    python=platform.python_version(), plan=" ".join(run["actions"])))
    print(f"Wrote {len(ALGORITHMS)*len(SCENARIOS)} rows to {args.output}")


if __name__ == "__main__":
    main()
