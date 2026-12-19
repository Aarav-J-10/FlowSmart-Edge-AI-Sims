"""Conditional arithmetic only. No adoption, price or weather data were collected."""
from pathlib import Path
import argparse
import csv

ROOT = Path(__file__).resolve().parents[1]


def annual(kg_saved_per_window, daily_windows, days, adoption, uptime, seasonal, rebound):
    if not (0 <= adoption <= 1 and 0 <= uptime <= 1 and 0 <= rebound <= 1):
        raise ValueError("Shares must be in [0,1]")
    return kg_saved_per_window * daily_windows * days * adoption * uptime * seasonal * (1 - rebound) / 1000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("equipment", "installation", "service-year", "watts", "price-kwh", "replacements"):
        parser.add_argument("--" + flag, type=float)
    args = parser.parse_args()
    if any(v is not None for v in vars(args).values()):
        if not all(v is not None and v >= 0 for v in vars(args).values()):
            parser.error("Supply all six nonnegative cost assumptions in one currency")
        kwh = 5 * 365 * 24 * args.watts / 1000
        total = args.equipment + args.installation + args.replacements + 5 * args.service_year + kwh * args.price_kwh
        print(f"Five-year power demand {kwh:,.1f} kWh, undiscounted cost {total:,.2f}")
    with (ROOT / "evidence/legacy/effects.csv").open(encoding="utf8") as stream:
        effects = list(csv.DictReader(stream))
    output = []
    for row in effects:
        if row["metric"] != "co2_kg" or row["comparison"] not in ("split_ad vs existing", "split_ad vs fixed2s_opt"):
            continue
        for name, hours, days, adoption, uptime, season, rebound in [
            ("dossier", 4, 300, 1, 1, 1, 0), ("intermittent", 1, 180, 0.5, 0.8, 0.7, 0.4),
            ("illustrative", 2, 250, 0.8, 0.9, 0.85, 0.2)]:
            delta = -float(row["difference"])
            output.append(dict(case=name, reference=row["reference_label"], kg_per_window=delta,
                               windows_per_day=hours, days=days, adoption=adoption, uptime=uptime,
                               season=season, rebound=rebound,
                               potential_tonnes_co2=annual(delta, hours, days, adoption, uptime, season, rebound)))
    assert len(output) == 6
    with (ROOT / "evidence/legacy/annual-scenarios.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=output[0])
        writer.writeheader()
        writer.writerows(output)


if __name__ == "__main__":
    main()
