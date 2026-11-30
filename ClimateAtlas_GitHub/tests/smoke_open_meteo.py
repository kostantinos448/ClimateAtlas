import requests
import json

URL = "https://archive-api.open-meteo.com/v1/archive"

params = {
    "latitude": 39.63,
    "longitude": 22.42,
    "start_date": "2023-01-01",
    "end_date": "2023-12-31",
    "daily": [
        "temperature_2m_mean",
        "temperature_2m_min",
        "temperature_2m_max"
    ],
    "temperature_unit": "celsius",
    "timezone": "auto",
    "models": "era5"
}

response = requests.get(
    URL,
    params=params,
    timeout=15
)

response.raise_for_status()

data = response.json()

print(json.dumps(data, indent=4))