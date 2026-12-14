"""Hourly weather and the listening Pi's CPU temperature for the page footer."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from threading import Event
from time import monotonic
from typing import TYPE_CHECKING
from urllib.parse import urlencode
from urllib.request import urlopen

from .source import Unavailable

if TYPE_CHECKING:
    from .api import Configured
    from .status import Status

log = logging.getLogger(__name__)

_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
_WEATHER_SECONDS = 30 * 60


@dataclass(frozen=True)
class Hour:
    label: str
    temperature: float
    code: int
    is_day: bool = True


@dataclass(frozen=True)
class Snapshot:
    current: Hour
    forecast: tuple[Hour, ...]
    cpu_celsius: float | None
    hour_key: str


def fetch(source: Configured) -> Snapshot | None:
    """Read BirdNET-Go's coordinates and CPU temperature, then fetch the forecast."""
    try:
        location = source.request("/settings/birdnet")
        if location[0] != 200:
            return None
        settings = json.loads(location[2])
        if not isinstance(settings, dict):
            return None
        coordinates = settings.get("birdnet", settings)
        if not isinstance(coordinates, dict):
            return None
        if coordinates.get("locationconfigured") is False:
            return None
        latitude, longitude = float(coordinates["latitude"]), float(coordinates["longitude"])
    except (Unavailable, KeyError, TypeError, ValueError):
        return None

    cpu_celsius = _cpu_temperature(source)
    query = urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,weather_code,is_day",
            "hourly": "temperature_2m,weather_code,is_day",
            "temperature_unit": "fahrenheit",
            "timezone": "auto",
            "forecast_days": 2,
        }
    )
    try:
        with urlopen(f"{_FORECAST_URL}?{query}", timeout=10) as response:
            payload = json.loads(response.read())
        return _parse(payload, cpu_celsius)
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        log.warning("Weather forecast was unavailable", exc_info=True)
        return None


def _cpu_temperature(source: Configured) -> float | None:
    try:
        answer = source.request("/system/temperature/cpu")
        if answer[0] != 200:
            return None
        payload = json.loads(answer[2])
    except (Unavailable, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    value = next(
        (
            payload[key]
            for key in ("celsius", "temperature", "temperatureCelsius", "temperature_celsius")
            if key in payload
        ),
        None,
    )
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse(payload: dict, cpu_celsius: float | None) -> Snapshot:
    current = payload["current"]
    hourly = payload["hourly"]
    current_time = current["time"]
    current_hour = Hour(
        "NOW",
        float(current["temperature_2m"]),
        int(current["weather_code"]),
        bool(current["is_day"]),
    )
    times = hourly["time"]
    temperatures = hourly["temperature_2m"]
    codes = hourly["weather_code"]
    daylight = hourly["is_day"]
    future = tuple(
        Hour(_label(stamp), float(temperatures[i]), int(codes[i]), bool(daylight[i]))
        for i, stamp in enumerate(times)
        if stamp > current_time
    )[:4]
    return Snapshot(current_hour, future, cpu_celsius, current_time)


def _label(stamp: str) -> str:
    hour = datetime.fromisoformat(stamp).strftime("%I %p")
    return hour.removeprefix("0")


def watch(
    source: Configured,
    status: Status,
    enabled: Callable[[], bool],
    stop: Event,
    first_fetch: Event,
) -> None:
    """Refresh weather outside the render loop; keep the last usable page data."""
    next_fetch = 0.0
    fetched = False
    while not stop.is_set():
        if enabled() and monotonic() >= next_fetch:
            try:
                if snapshot := fetch(source):
                    status.weather = snapshot
            except Exception:
                log.warning("Could not read weather or listening Pi temperature", exc_info=True)
            finally:
                if not fetched:
                    first_fetch.set()
                    fetched = True
            next_fetch = monotonic() + _WEATHER_SECONDS
        stop.wait(5)
