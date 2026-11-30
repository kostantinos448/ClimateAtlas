from datetime import date
import math

import meteostat as ms
import pandas as pd

from server.errors import ServiceError


def convert_value(value):

    if pd.isna(value):
        return None

    value = float(value)

    if not math.isfinite(value):
        return None

    return value


def fetch_data(year, lat, lon):

    point = ms.Point(lat, lon)

    start = date(year, 1, 1)
    end = date(year, 12, 31)

    try:

        stations = ms.stations.nearby(
            point,
            limit=4
        )

        if stations is None or stations.empty:

            raise ServiceError(
                "NO_DATA",
                "No nearby weather stations found."
            )

        ts = ms.daily(
    stations,
    start,
    end,
    parameters=[
        ms.Parameter.TEMP,
        ms.Parameter.TMIN,
        ms.Parameter.TMAX
    ]
)

        data = ms.interpolate(ts, point).fetch()

    except ServiceError:
        raise

    except Exception as error:

        raise ServiceError(
            "SOURCE_UNAVAILABLE",
            "Unable to retrieve Meteostat data."
        ) from error

    if data is None or data.empty:

        raise ServiceError(
            "NO_DATA",
            "No Meteostat temperature data available."
        )

    results = []

    for day, row in data.iterrows():

        results.append({
            "date": day.strftime("%Y-%m-%d"),
            "tavg": convert_value(row.get("temp")),
            "tmin": convert_value(row.get("tmin")),
            "tmax": convert_value(row.get("tmax"))
        })

    return results