import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def get_coordinates(city: str) -> tuple[float, float]:
    """Look up the latitude and longitude of a city."""
    response = requests.get(GEOCODING_URL, params={"name": city, "count": 1}, timeout=10)
    response.raise_for_status()
    results = response.json().get("results")
    if not results:
        raise ValueError(f"City '{city}' not found")
    return results[0]["latitude"], results[0]["longitude"]


def get_current_weather(latitude: float, longitude: float) -> dict:
    """Get the current temperature and wind speed at a location."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,wind_speed_10m",
    }
    response = requests.get(WEATHER_URL, params=params, timeout=10)
    print("Status code:", response.status_code)
    response.raise_for_status()  # Raise an error if the status code is not 2xx
    return response.json()


if __name__ == "__main__":
    city = input("City: ")
    latitude, longitude = get_coordinates(city)
    data = get_current_weather(latitude, longitude)

    current = data["current"]
    units = data["current_units"]
    print(f"Coordinates of {city}: Latitude {latitude}, Longitude {longitude}")
    print(f"Temperature in {city}: {current['temperature_2m']} {units['temperature_2m']}")
    print(f"Wind speed in {city}: {current['wind_speed_10m']} {units['wind_speed_10m']}")
