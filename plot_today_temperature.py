#!/usr/bin/env python3
"""Plot today's hourly temperature from Open-Meteo and save it as an image."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt

from fetch_today_hourly_weather import fetch_today_hourly_weather, geocode_city


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Save a Matplotlib chart of today's hourly temperature."
    )
    parser.add_argument("--city", default="Seoul", help="City name to search.")
    parser.add_argument("--latitude", type=float, help="Latitude. Requires --longitude.")
    parser.add_argument("--longitude", type=float, help="Longitude. Requires --latitude.")
    parser.add_argument(
        "--timezone",
        default="Asia/Seoul",
        help="Timezone for today's hourly range, for example Asia/Seoul or auto.",
    )
    parser.add_argument(
        "--output",
        default="today_temperature.png",
        help="Output image path. Defaults to today_temperature.png.",
    )
    return parser.parse_args()


def resolve_location(args: argparse.Namespace) -> tuple[float, float, str]:
    if (args.latitude is None) != (args.longitude is None):
        raise SystemExit("Use --latitude and --longitude together.")

    if args.latitude is not None and args.longitude is not None:
        return args.latitude, args.longitude, f"{args.latitude}, {args.longitude}"

    latitude, longitude, city, country = geocode_city(args.city)
    return latitude, longitude, f"{city}, {country}".strip(", ")


def plot_temperature(data: dict, location: str, output_path: Path) -> None:
    hourly = data["hourly"]
    times = [datetime.fromisoformat(value) for value in hourly["time"]]
    temperatures = hourly["temperature_2m"]
    temperature_unit = data.get("hourly_units", {}).get("temperature_2m", "C")

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(times, temperatures, marker="o", linewidth=2.2, color="C0")
    ax.fill_between(times, temperatures, min(temperatures) - 1, color="#f3b08d", alpha=0.25)

    ax.set_title(f"Today's Hourly Temperature - {location}")
    ax.set_xlabel("Time")
    ax.set_ylabel(f"Temperature ({temperature_unit})")
    ax.grid(True, linestyle="--", alpha=0.35)

    ax.set_xticks(times[::2])
    ax.set_xticklabels([time.strftime("%H:%M") for time in times[::2]], rotation=45)

    min_temp = min(temperatures)
    max_temp = max(temperatures)
    min_index = temperatures.index(min_temp)
    max_index = temperatures.index(max_temp)
    ax.annotate(
        f"Min {min_temp}{temperature_unit}",
        xy=(times[min_index], min_temp),
        xytext=(0, -28),
        textcoords="offset points",
        ha="center",
        arrowprops={"arrowstyle": "->", "color": "#555555"},
    )
    ax.annotate(
        f"Max {max_temp}{temperature_unit}",
        xy=(times[max_index], max_temp),
        xytext=(0, 24),
        textcoords="offset points",
        ha="center",
        arrowprops={"arrowstyle": "->", "color": "#555555"},
    )

    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def main() -> None:
    args = parse_args()
    latitude, longitude, location = resolve_location(args)
    data = fetch_today_hourly_weather(latitude, longitude, args.timezone)
    output_path = Path(args.output)
    plot_temperature(data, location, output_path)
    print(f"Saved temperature chart to {output_path}")


if __name__ == "__main__":
    main()
