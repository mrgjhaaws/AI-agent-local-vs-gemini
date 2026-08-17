"""Weather tool — uses Open-Meteo (free, no API key required)."""
import requests


def weather(city: str) -> str:
    """Fetch current weather for a city using Open-Meteo's free API."""
    try:
        # Step 1: geocode the city name to lat/lon
        geo_resp = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1},
            timeout=10,
        )
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()

        if not geo_data.get("results"):
            return f"Could not find a location matching '{city}'."

        place = geo_data["results"][0]
        lat, lon = place["latitude"], place["longitude"]
        display_name = f"{place['name']}, {place.get('country', '')}".strip(", ")

        # Step 2: fetch current weather for those coordinates
        weather_resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
            },
            timeout=10,
        )
        weather_resp.raise_for_status()
        current = weather_resp.json()["current"]

        temp = current["temperature_2m"]
        humidity = current["relative_humidity_2m"]
        wind = current["wind_speed_10m"]
        condition = _weather_code_to_text(current["weather_code"])

        return (
            f"Weather in {display_name}: {condition}, {temp}°C, "
            f"{humidity}% humidity, wind {wind} km/h."
        )

    except requests.exceptions.RequestException as e:
        return f"(error) Weather lookup failed: {e}"


def _weather_code_to_text(code: int) -> str:
    """Map Open-Meteo's WMO weather codes to readable text."""
    mapping = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Fog", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
        80: "Rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
        95: "Thunderstorm", 96: "Thunderstorm with hail",
    }
    return mapping.get(code, "Unknown conditions")
