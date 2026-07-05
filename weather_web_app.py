#!/usr/bin/env python3
"""Weather search web page backed by Open-Meteo and Matplotlib."""

from __future__ import annotations

import base64
import os
from datetime import datetime
from io import BytesIO

os.environ.setdefault("MPLCONFIGDIR", ".matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", ".cache")

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from flask import Flask, render_template_string, request

from fetch_today_hourly_weather import fetch_today_hourly_weather, geocode_city


app = Flask(__name__)


WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


PAGE_TEMPLATE = """
<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>오늘 날씨 검색</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #1c1f24;
      --muted: #68707d;
      --line: #d9dee7;
      --panel: #ffffff;
      --accent: #0f766e;
      --accent-dark: #115e59;
      --soft: #eef7f5;
      --warn: #b45309;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      color: var(--ink);
      background: #f6f8fb;
    }

    main {
      max-width: 1180px;
      margin: 0 auto;
      padding: 32px 20px 44px;
    }

    .topbar {
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 24px;
      margin-bottom: 22px;
    }

    h1 {
      margin: 0 0 8px;
      font-size: 30px;
      line-height: 1.2;
      font-weight: 750;
    }

    .subtitle {
      margin: 0;
      color: var(--muted);
      font-size: 15px;
    }

    form {
      display: grid;
      grid-template-columns: minmax(220px, 360px) auto;
      gap: 10px;
      align-items: center;
      min-width: min(100%, 500px);
    }

    input {
      width: 100%;
      height: 44px;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 0 14px;
      font-size: 16px;
      background: #ffffff;
      color: var(--ink);
    }

    input:focus {
      outline: 3px solid rgba(15, 118, 110, 0.18);
      border-color: var(--accent);
    }

    button {
      height: 44px;
      border: 0;
      border-radius: 8px;
      padding: 0 18px;
      background: var(--accent);
      color: #ffffff;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
    }

    button:hover {
      background: var(--accent-dark);
    }

    .notice {
      margin: 16px 0;
      padding: 12px 14px;
      border: 1px solid #f1c27d;
      border-radius: 8px;
      color: var(--warn);
      background: #fff8ed;
    }

    .summary {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }

    .metric {
      min-height: 96px;
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
    }

    .metric span {
      display: block;
      margin-bottom: 10px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 650;
    }

    .metric strong {
      display: block;
      font-size: 24px;
      line-height: 1.15;
      overflow-wrap: anywhere;
    }

    .chart {
      padding: 18px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
    }

    .chart img {
      display: block;
      width: 100%;
      height: auto;
    }

    .table-wrap {
      margin-top: 16px;
      overflow-x: auto;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
    }

    table {
      width: 100%;
      min-width: 720px;
      border-collapse: collapse;
      font-size: 14px;
    }

    th,
    td {
      padding: 12px 14px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      white-space: nowrap;
    }

    th {
      color: #3c4654;
      background: var(--soft);
      font-size: 13px;
    }

    tr:last-child td {
      border-bottom: 0;
    }

    @media (max-width: 820px) {
      main {
        padding: 22px 14px 32px;
      }

      .topbar {
        display: block;
      }

      form {
        grid-template-columns: 1fr;
        margin-top: 18px;
        min-width: 0;
      }

      .summary {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }

    @media (max-width: 520px) {
      h1 {
        font-size: 24px;
      }

      .summary {
        grid-template-columns: 1fr;
      }

      .chart {
        padding: 10px;
      }
    }
  </style>
</head>
<body>
  <main>
    <section class="topbar">
      <div>
        <h1>오늘 날씨 검색</h1>
        <p class="subtitle">위치를 입력하면 Open-Meteo에서 오늘 시간별 날씨를 불러옵니다.</p>
      </div>
      <form method="get">
        <input name="city" value="{{ city }}" placeholder="예: Seoul, Busan, Tokyo" autocomplete="off">
        <button type="submit">검색</button>
      </form>
    </section>

    {% if error %}
      <div class="notice">{{ error }}</div>
    {% endif %}

    {% if result %}
      <section class="summary" aria-label="weather summary">
        <div class="metric">
          <span>위치</span>
          <strong>{{ result.location }}</strong>
        </div>
        <div class="metric">
          <span>최저 / 최고</span>
          <strong>{{ result.min_temp }}{{ result.temp_unit }} / {{ result.max_temp }}{{ result.temp_unit }}</strong>
        </div>
        <div class="metric">
          <span>최대 강수확률</span>
          <strong>{{ result.max_rain_probability }}%</strong>
        </div>
        <div class="metric">
          <span>현재 시간대</span>
          <strong>{{ result.current_temp }}{{ result.temp_unit }}</strong>
        </div>
      </section>

      <section class="chart">
        <img src="data:image/png;base64,{{ result.chart }}" alt="{{ result.location }} 오늘 시간별 기온 그래프">
      </section>

      <section class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>시간</th>
              <th>기온</th>
              <th>습도</th>
              <th>강수확률</th>
              <th>강수량</th>
              <th>풍속</th>
              <th>날씨</th>
            </tr>
          </thead>
          <tbody>
            {% for row in result.rows %}
              <tr>
                <td>{{ row.time }}</td>
                <td>{{ row.temperature }}{{ result.temp_unit }}</td>
                <td>{{ row.humidity }}%</td>
                <td>{{ row.rain_probability }}%</td>
                <td>{{ row.precipitation }}mm</td>
                <td>{{ row.wind_speed }}km/h</td>
                <td>{{ row.weather }}</td>
              </tr>
            {% endfor %}
          </tbody>
        </table>
      </section>
    {% endif %}
  </main>
</body>
</html>
"""


def make_temperature_chart(data: dict, location: str) -> str:
    hourly = data["hourly"]
    times = [datetime.fromisoformat(value) for value in hourly["time"]]
    temperatures = hourly["temperature_2m"]
    temperature_unit = data.get("hourly_units", {}).get("temperature_2m", "C")

    fig, ax = plt.subplots(figsize=(12, 5.8))
    ax.plot(times, temperatures, marker="o", linewidth=2.4, color="#0f766e")
    ax.fill_between(
        times,
        temperatures,
        min(temperatures) - 1,
        color="#99d3cb",
        alpha=0.32,
    )
    ax.set_title(f"Today's Hourly Temperature - {location}", pad=14)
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
    image = BytesIO()
    fig.savefig(image, format="png", dpi=160)
    plt.close(fig)
    image.seek(0)
    return base64.b64encode(image.read()).decode("ascii")


def build_result(city: str) -> dict:
    latitude, longitude, location_city, country = geocode_city(city)
    location = f"{location_city}, {country}".strip(", ")
    data = fetch_today_hourly_weather(latitude, longitude, "Asia/Seoul")
    hourly = data["hourly"]
    temperature_unit = data.get("hourly_units", {}).get("temperature_2m", "C")

    temperatures = hourly["temperature_2m"]
    rain_probabilities = hourly["precipitation_probability"]
    now_hour = datetime.now().hour
    current_index = min(now_hour, len(temperatures) - 1)

    rows = []
    for index, timestamp in enumerate(hourly["time"]):
        weather_code = hourly["weather_code"][index]
        rows.append(
            {
                "time": datetime.fromisoformat(timestamp).strftime("%H:%M"),
                "temperature": temperatures[index],
                "humidity": hourly["relative_humidity_2m"][index],
                "rain_probability": rain_probabilities[index],
                "precipitation": hourly["precipitation"][index],
                "wind_speed": hourly["wind_speed_10m"][index],
                "weather": WEATHER_CODES.get(weather_code, f"Code {weather_code}"),
            }
        )

    return {
        "location": location,
        "temp_unit": temperature_unit,
        "min_temp": min(temperatures),
        "max_temp": max(temperatures),
        "max_rain_probability": max(rain_probabilities),
        "current_temp": temperatures[current_index],
        "chart": make_temperature_chart(data, location),
        "rows": rows,
    }


@app.route("/")
def index():
    city = request.args.get("city", "Seoul").strip() or "Seoul"
    result = None
    error = None

    try:
        result = build_result(city)
    except SystemExit as exc:
        error = str(exc)
    except Exception as exc:
        error = f"날씨 정보를 불러오지 못했습니다: {exc}"

    return render_template_string(
        PAGE_TEMPLATE,
        city=city,
        result=result,
        error=error,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
