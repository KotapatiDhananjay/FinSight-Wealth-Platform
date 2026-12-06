"""Run a compact FinSight final demonstration from the command line."""
from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.optimizer import get_profile_result, get_profiles, optimize_portfolio, calculate_metrics


def main() -> None:
    capital = 100000.0
    print("=" * 68)
    print("FINSIGHT WEALTH PLATFORM - FINAL DEMO")
    print("=" * 68)
    print(f"Illustrative capital: Rs. {capital:,.2f}")
    for profile in get_profiles():
        result = get_profile_result(profile)
        weights = optimize_portfolio(profile)
        metrics = calculate_metrics(weights)
        print(f"\n{profile.replace('_', ' ').title()}")
        print(f"  Annualized historical return: {metrics['expected_return']:.2%}")
        print(f"  Annualized historical volatility: {metrics['volatility']:.2%}")
        print(f"  Historical Sharpe ratio: {metrics['sharpe_ratio']:.3f}")
        print(f"  Profile target return: {result['expected_return_pct']:.2f}%")
        print("  Largest allocations:")
        for asset, weight in sorted(result["weights"].items(), key=lambda item: item[1], reverse=True)[:3]:
            print(f"    {asset:<14} {weight:>7.2%}  Rs. {capital * weight:,.2f}")
        if float(result["max_equity_pct"]) < 100:
            print("  WARNING: current all-equity universe exceeds this profile's equity cap.")
    print("\nThis is a historical research demonstration, not investment advice.")


if __name__ == "__main__":
    main()
