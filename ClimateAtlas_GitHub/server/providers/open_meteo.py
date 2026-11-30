import requests

from server.errors import ServiceError

URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_data(year, lat, lon):

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": f"{year}-01-01",
        "end_date": f"{year}-12-31",
        "daily": [
            "temperature_2m_mean",
            "temperature_2m_min",
            "temperature_2m_max"
        ],
        "temperature_unit": "celsius",
        "timezone": "auto",
        "models": "era5"
    }

    try:

        response = requests.get(
            URL,
            params=params,
            timeout=(5, 15)
        )

        response.raise_for_status()

        data = response.json()

    except requests.exceptions.Timeout:

        raise ServiceError(
            "SOURCE_UNAVAILABLE",
            "Open-Meteo request timed out."
        )

    except requests.exceptions.RequestException:

        raise ServiceError(
            "SOURCE_UNAVAILABLE",
            "Unable to retrieve data from Open-Meteo."
        )

    daily = data.get("daily")

    if not daily or not daily.get("time"):

        raise ServiceError(
            "NO_DATA",
            "No daily temperature data available."
        )

    results = []

    for i, date in enumerate(daily["time"]):

        results.append({
            "date": date,
            "tavg": daily["temperature_2m_mean"][i],
            "tmin": daily["temperature_2m_min"][i],
            "tmax": daily["temperature_2m_max"][i]
        })

    return results