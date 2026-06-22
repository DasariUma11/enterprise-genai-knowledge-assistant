"""Real-time weather for the user's detected location."""

from __future__ import annotations

from datetime import datetime, timezone

import requests
import streamlit as st

from app.core.app_settings import settings

WMO_CONDITIONS: dict[int, tuple[str, str]] = {
    0: ("Clear sky", "☀️"),
    1: ("Mainly clear", "🌤️"),
    2: ("Partly cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Foggy", "🌫️"),
    48: ("Depositing rime fog", "🌫️"),
    51: ("Light drizzle", "🌦️"),
    53: ("Drizzle", "🌦️"),
    55: ("Dense drizzle", "🌧️"),
    61: ("Slight rain", "🌧️"),
    63: ("Rain", "🌧️"),
    65: ("Heavy rain", "🌧️"),
    71: ("Slight snow", "🌨️"),
    73: ("Snow", "🌨️"),
    75: ("Heavy snow", "❄️"),
    80: ("Rain showers", "🌦️"),
    81: ("Rain showers", "🌧️"),
    82: ("Violent rain showers", "⛈️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm with hail", "⛈️"),
    99: ("Thunderstorm with hail", "⛈️"),
}

OWM_ICONS: dict[str, str] = {
    "Clear": "☀️",
    "Clouds": "☁️",
    "Rain": "🌧️",
    "Drizzle": "🌦️",
    "Thunderstorm": "⛈️",
    "Snow": "🌨️",
    "Mist": "🌫️",
    "Smoke": "🌫️",
    "Haze": "🌫️",
    "Dust": "🌫️",
    "Fog": "🌫️",
    "Sand": "🌫️",
    "Ash": "🌫️",
    "Squall": "💨",
    "Tornado": "🌪️",
}


def _wmo_condition(code: int) -> tuple[str, str]:
    return WMO_CONDITIONS.get(code, ("Unknown", "🌡️"))


def _format_location(name: str, region: str | None, country: str | None) -> str:
    parts = [name]
    if region and region != name:
        parts.append(region)
    if country:
        parts.append(country)
    return ", ".join(parts)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_location_from_ip() -> dict | None:
    """Detect approximate location from the client's public IP."""
    try:
        response = requests.get("https://ipwho.is/", timeout=8)
        response.raise_for_status()
        data = response.json()
        if not data.get("success"):
            return None

        lat = data.get("latitude")
        lon = data.get("longitude")
        if lat is None or lon is None:
            return None

        return {
            "lat": float(lat),
            "lon": float(lon),
            "location": _format_location(
                data.get("city") or "Your location",
                data.get("region"),
                data.get("country"),
            ),
            "source": "ip",
        }
    except requests.RequestException:
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def geocode_city(city: str) -> dict | None:
    """Fallback: resolve a city name to coordinates."""
    city = city.strip()
    if not city:
        return None

    try:
        response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=8,
        )
        response.raise_for_status()
        results = response.json().get("results") or []
        if not results:
            return None

        place = results[0]
        return {
            "lat": float(place["latitude"]),
            "lon": float(place["longitude"]),
            "location": _format_location(
                place.get("name", city),
                place.get("admin1"),
                place.get("country"),
            ),
            "source": "city",
        }
    except requests.RequestException:
        return None


def resolve_location() -> dict | None:
    """Prefer live IP location; fall back to configured city."""
    return fetch_location_from_ip() or geocode_city(settings.weather_city)


def _fetch_openweather(lat: float, lon: float, location: str) -> dict | None:
    if not settings.openweather_api_key_configured:
        return None

    try:
        response = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={
                "lat": lat,
                "lon": lon,
                "appid": settings.openweather_api_key.strip(),
                "units": "metric",
            },
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()

        weather = (payload.get("weather") or [{}])[0]
        main = payload.get("main") or {}
        wind = payload.get("wind") or {}
        updated_unix = payload.get("dt")

        condition_main = weather.get("main", "Unknown")
        icon = OWM_ICONS.get(condition_main, "🌡️")
        description = weather.get("description", condition_main).title()
        wind_ms = wind.get("speed")

        updated_at = None
        if updated_unix:
            updated_at = datetime.fromtimestamp(updated_unix, tz=timezone.utc).strftime("%H:%M UTC")

        return {
            "location": location,
            "temperature_c": main.get("temp"),
            "feels_like_c": main.get("feels_like"),
            "humidity_pct": main.get("humidity"),
            "wind_kmh": wind_ms * 3.6 if isinstance(wind_ms, (int, float)) else None,
            "condition": description,
            "icon": icon,
            "provider": "OpenWeatherMap",
            "updated_at": updated_at,
        }
    except requests.RequestException:
        return None


def _fetch_open_meteo(lat: float, lon: float, location: str) -> dict | None:
    try:
        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": (
                    "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "weather_code,wind_speed_10m"
                ),
                "timezone": "auto",
            },
            timeout=8,
        )
        response.raise_for_status()
        current = response.json().get("current") or {}
        if not current:
            return None

        code = int(current.get("weather_code", -1))
        condition, icon = _wmo_condition(code)
        updated_raw = current.get("time")

        updated_at = None
        if updated_raw:
            try:
                updated_at = datetime.fromisoformat(updated_raw).strftime("%H:%M local")
            except ValueError:
                updated_at = updated_raw

        return {
            "location": location,
            "temperature_c": current.get("temperature_2m"),
            "feels_like_c": current.get("apparent_temperature"),
            "humidity_pct": current.get("relative_humidity_2m"),
            "wind_kmh": current.get("wind_speed_10m"),
            "condition": condition,
            "icon": icon,
            "provider": "Open-Meteo",
            "updated_at": updated_at,
        }
    except requests.RequestException:
        return None


@st.cache_data(ttl=300, show_spinner=False)
def fetch_weather(lat: float, lon: float, location: str) -> dict | None:
    """Fetch current weather for coordinates (refreshed every 5 minutes)."""
    return _fetch_openweather(lat, lon, location) or _fetch_open_meteo(lat, lon, location)


def clear_weather_cache() -> None:
    fetch_location_from_ip.clear()
    geocode_city.clear()
    fetch_weather.clear()


def render_weather_widget() -> None:
    """Render live location weather at the bottom of the sidebar."""
    st.divider()

    header_col, refresh_col = st.columns([3, 1])
    with header_col:
        st.markdown("**Live Weather**")
    with refresh_col:
        if st.button("↻", key="weather_refresh", help="Refresh weather"):
            clear_weather_cache()
            st.rerun()

    location = resolve_location()
    if not location:
        st.caption("Could not detect your location.")
        st.caption("Set `WEATHER_CITY` in `.env` or check your network connection.")
        return

    data = fetch_weather(location["lat"], location["lon"], location["location"])
    if not data:
        st.caption(f"Unable to load weather for {location['location']}.")
        if not settings.openweather_api_key_configured:
            st.caption("Add `OPENWEATHER_API_KEY` to `.env` for OpenWeatherMap data.")
        return

    temp = data.get("temperature_c")
    feels = data.get("feels_like_c")
    humidity = data.get("humidity_pct")
    wind = data.get("wind_kmh")

    temp_str = f"{temp:.0f}°C" if isinstance(temp, (int, float)) else "—"
    feels_str = f"{feels:.0f}°C" if isinstance(feels, (int, float)) else "—"
    humidity_str = f"{humidity:.0f}%" if isinstance(humidity, (int, float)) else "—"
    wind_str = f"{wind:.0f} km/h" if isinstance(wind, (int, float)) else "—"

    source_label = "Detected location" if location["source"] == "ip" else "Configured city"
    updated = data.get("updated_at") or "just now"
    provider = data.get("provider", "Weather API")

    st.markdown(
        f"""
        <div class="weather-card">
            <div class="weather-header">
                <span class="weather-icon">{data["icon"]}</span>
                <div>
                    <div class="weather-location">{data["location"]}</div>
                    <div class="weather-condition">{data["condition"]}</div>
                </div>
            </div>
            <div class="weather-temp">{temp_str}</div>
            <div class="weather-meta">
                <span>Feels like {feels_str}</span>
                <span>Humidity {humidity_str}</span>
                <span>Wind {wind_str}</span>
                <span class="weather-updated">{source_label} · {provider} · {updated}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
