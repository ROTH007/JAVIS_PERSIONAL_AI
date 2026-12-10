"""Current weather for the one configured location. Read-only."""

from typing import Protocol

from pydantic import BaseModel, Field


class Location(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class CurrentWeather(BaseModel):
    location: str
    observed_at: str  # local time at the location, ISO 8601
    temperature_c: float
    feels_like_c: float
    humidity_percent: float
    precipitation_mm: float
    wind_kmh: float
    code: int  # WMO weather interpretation code


class WeatherSource(Protocol):
    def current(self) -> CurrentWeather:
        """Raise WeatherUnavailable if the reading cannot be fetched."""
        ...
