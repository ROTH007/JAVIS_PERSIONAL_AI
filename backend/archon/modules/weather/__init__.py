"""Turn a weather reading into a reply. No model is involved, so no number can be invented."""

import re

from archon.core.contracts.weather import CurrentWeather

NOT_CONFIGURED = (
    "Weather isn't set up yet. Add WEATHER_CITY, WEATHER_LATITUDE and WEATHER_LONGITUDE "
    "to your .env file and restart the backend."
)
UNREACHABLE = "I couldn't reach the weather service just now. Check your internet connection."

# WMO weather interpretation codes, as used by Open-Meteo.
_CONDITIONS = {
    0: "clear sky",
    1: "mostly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "freezing fog",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    56: "freezing drizzle",
    57: "heavy freezing drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    66: "freezing rain",
    67: "heavy freezing rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    77: "snow grains",
    80: "light rain showers",
    81: "rain showers",
    82: "violent rain showers",
    85: "snow showers",
    86: "heavy snow showers",
    95: "a thunderstorm",
    96: "a thunderstorm with hail",
    99: "a thunderstorm with heavy hail",
}
_LATER = re.compile(r"\b(?:tomorrow|tonight|later|week|weekend|forecast|will)\b", re.IGNORECASE)


def describe_weather(reading: CurrentWeather, question: str) -> str:
    condition = _CONDITIONS.get(reading.code, "unclear conditions")
    text = (
        f"In {reading.location} right now: {condition}, {round(reading.temperature_c)}°C "
        f"(feels like {round(reading.feels_like_c)}°C), "
        f"humidity {round(reading.humidity_percent)}%, "
        f"wind {round(reading.wind_kmh)} km/h."
    )
    if reading.precipitation_mm > 0:
        text += f" Precipitation: {reading.precipitation_mm:g} mm."
    if _LATER.search(question):
        text += " I only have current conditions, not a forecast."
    return f"{text} Source: Open-Meteo, as of {reading.observed_at[-5:]} local time."
