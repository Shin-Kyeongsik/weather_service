#!/usr/bin/env python3
"""Fetch today's hourly weather from the Open-Meteo API.

Default location is Seoul. You can pass a city name, or latitude/longitude.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_json(url: str, params: dict[str, str | int | float]) -> dict:
    request_url = f"{url}?{urlencode(params)}"
    try:
        with urlopen(request_url, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise SystemExit(f"HTTP error {error.code}: {error.reason}") from error
    except URLError as error:
        raise SystemExit(f"Network error: {error.reason}") from error


def geocode_city(city: str) -> tuple[float, float, str, str]:
    data = fetch_json(
        GEOCODING_URL,
        {
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json",
        },
    )
    results = data.get("results", [])
    if not results:
        raise SystemExit(f"No location found for city: {city}")

    first = results[0]
    location_name = first["name"]
    country = first.get("country", "")
    return first["latitude"], first["longitude"], location_name, country


def fetch_today_hourly_weather(
    latitude: float,
    longitude: float,
    timezone: str,
) -> dict:
    today = date.today().isoformat()
    return fetch_json(
        FORECAST_URL,
        {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": ",".join(
                [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "precipitation_probability",
                    "precipitation",
                    "weather_code",
                    "wind_speed_10m",
                ]
            ),
            "start_date": today,
            "end_date": today,
            "timezone": timezone,
        },
    )


def print_hourly_weather(data: dict, location: str) -> None:
    hourly = data["hourly"]
    units = data.get("hourly_units", {})

    print(f"Hourly weather for {location}")
    print(
        "time | "
        f"temp ({units.get('temperature_2m', 'C')}) | "
        f"humidity ({units.get('relative_humidity_2m', '%')}) | "
        f"rain prob ({units.get('precipitation_probability', '%')}) | "
        f"rain ({units.get('precipitation', 'mm')}) | "
        f"wind ({units.get('wind_speed_10m', 'km/h')}) | "
        "weather code"
    )
    print("-" * 96)

    for index, timestamp in enumerate(hourly["time"]):
        print(
            f"{timestamp} | "
            f"{hourly['temperature_2m'][index]} | "
            f"{hourly['relative_humidity_2m'][index]} | "
            f"{hourly['precipitation_probability'][index]} | "
            f"{hourly['precipitation'][index]} | "
            f"{hourly['wind_speed_10m'][index]} | "
            f"{hourly['weather_code'][index]}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch today's weather in 1-hour intervals from Open-Meteo."
    )
    parser.add_argument("--city", default="Seoul", help="City name to search.")
    parser.add_argument("--latitude", type=float, help="Latitude. Requires --longitude.")
    parser.add_argument("--longitude", type=float, help="Longitude. Requires --latitude.")
    parser.add_argument(
        "--timezone",
        default="Asia/Seoul",
        help="Timezone for today's hourly range, for example Asia/Seoul or auto.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if (args.latitude is None) != (args.longitude is None):
        raise SystemExit("Use --latitude and --longitude together.")

    if args.latitude is not None and args.longitude is not None:
        latitude = args.latitude
        longitude = args.longitude
        location = f"{latitude}, {longitude}"
    else:
        latitude, longitude, city, country = geocode_city(args.city)
        location = f"{city}, {country}".strip(", ")

    data = fetch_today_hourly_weather(latitude, longitude, args.timezone)
    print_hourly_weather(data, location)


if __name__ == "__main__":
    main()
