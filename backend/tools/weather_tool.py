"""
Weather tool: uses Open-Meteo (free, no API key required).
Two calls happen under the hood: geocode the place name into coordinates,
then fetch current weather for those coordinates.
"""

import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "depositing rime fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "dense drizzle",
    61: "slight rain",
    63: "moderate rain",
    65: "heavy rain",
    71: "slight snow",
    73: "moderate snow",
    75: "heavy snow",
    80: "slight rain showers",
    81: "moderate rain showers",
    82: "violent rain showers",
    95: "thunderstorm",
}


def get_weather(location: str) -> str:
    """Get the current weather for a named location, e.g. 'Kannur' or 'Bangalore, India'."""
    try:
        geo_resp = requests.get(
            GEOCODE_URL, params={"name": location, "count": 1}, timeout=10
        )
        geo_data = geo_resp.json()
        results = geo_data.get("results")

        if not results:
            return f"Could not find a location matching '{location}'."

        place = results[0]
        lat, lon = place["latitude"], place["longitude"]
        display_name = f"{place.get('name')}, {place.get('country', '')}".strip(", ")

        weather_resp = requests.get(
            WEATHER_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
            },
            timeout=10,
        )
        current = weather_resp.json().get("current", {})

        temp = current.get("temperature_2m")
        humidity = current.get("relative_humidity_2m")
        wind = current.get("wind_speed_10m")
        code = current.get("weather_code")
        condition = WEATHER_CODES.get(code, "unknown conditions")

        return (
            f"Current weather in {display_name}: {condition}, "
            f"temperature {temp}°C, humidity {humidity}%, wind {wind} km/h."
        )
    except Exception as e:
        return f"Weather lookup failed: {e}"