"""Local command-line entry point; same defaults as the future application."""
import argparse
import json
from dataclasses import asdict
from .parser import parse_vrp
from .solver import solve


def main():
    parser = argparse.ArgumentParser(description="Solve a single-depot EUC_2D CVRP instance.")
    parser.add_argument("instance", help="Path to a compatible .vrp file")
    parser.add_argument("--time-limit", type=float, default=30.0, help="Optimization deadline in seconds (default: 30)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    instance = parse_vrp(args.instance)
    result = solve(instance, time_limit=args.time_limit, seed=args.seed)
    print(json.dumps(asdict(result), indent=2))
    if not result.feasible:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
