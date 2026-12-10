"""Open-Meteo: free, no API key. Only the configured coordinates leave the machine."""

import httpx

from archon.core.contracts.errors import WeatherUnavailable
from archon.core.contracts.weather import CurrentWeather, Location

URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_S = 8.0
FIELDS = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,"
    "precipitation,wind_speed_10m,weather_code"
)


class OpenMeteoWeather:
    def __init__(self, location: Location, *, transport: httpx.BaseTransport | None = None) -> None:
        self.location = location
        self._transport = transport

    def current(self) -> CurrentWeather:
        params: dict[str, str | float] = {
            "latitude": self.location.latitude,
            "longitude": self.location.longitude,
            "current": FIELDS,
            "timezone": "auto",
        }
        try:
            with httpx.Client(timeout=TIMEOUT_S, transport=self._transport) as client:
                response = client.get(URL, params=params)
                response.raise_for_status()
                data = response.json()["current"]
            return CurrentWeather(
                location=self.location.name,
                observed_at=data["time"],
                temperature_c=data["temperature_2m"],
                feels_like_c=data["apparent_temperature"],
                humidity_percent=data["relative_humidity_2m"],
                precipitation_mm=data["precipitation"],
                wind_kmh=data["wind_speed_10m"],
                code=data["weather_code"],
            )
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise WeatherUnavailable(type(exc).__name__) from exc
