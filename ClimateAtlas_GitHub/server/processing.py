import math
import statistics
import calendar

from server.errors import ServiceError


def is_valid(value):

    return (
        type(value) in (int, float)
        and math.isfinite(value)
    )


def get_extreme_days(days):

    hottest = max(days, key=lambda d: d["tavg"])
    coldest = min(days, key=lambda d: d["tavg"])

    return {
        "hottest_day": {
            "date": hottest["date"],
            "tavg": round(hottest["tavg"], 2)
        },
        "coldest_day": {
            "date": coldest["date"],
            "tavg": round(coldest["tavg"], 2)
        }
    }


def get_max_range_day(days):

    valid_days = [
        day for day in days
        if is_valid(day["tmin"])
        and is_valid(day["tmax"])
    ]

    if not valid_days:
        raise ServiceError(
            "NO_DATA",
            "No valid daily temperature ranges."
        )

    day = max(
        valid_days,
        key=lambda d: d["tmax"] - d["tmin"]
    )

    return {
        "date": day["date"],
        "tmin": round(day["tmin"], 2),
        "tmax": round(day["tmax"], 2),
        "range": round(day["tmax"] - day["tmin"], 2)
    }


def calculate_stats(year, days, valid_days):

    temperatures = [
        day["tavg"] for day in valid_days
    ]

    count = len(temperatures)

    expected_days = 366 if calendar.isleap(year) else 365

    monthly_mean = []

    for month in range(1, 13):

        monthly_temperatures = [
            day["tavg"] for day in valid_days
            if int(day["date"][5:7]) == month
        ]

        if monthly_temperatures:
            monthly_mean.append(
                round(statistics.mean(monthly_temperatures), 2)
            )
        else:
            monthly_mean.append(None)

    hot_days = sum(
        1 for day in days
        if is_valid(day["tmax"])
        and day["tmax"] > 30.0
    )

    frost_days = sum(
        1 for day in days
        if is_valid(day["tmin"])
        and day["tmin"] < 0.0
    )

    return {
        "count": count,
        "expected_days": expected_days,
        "missing": expected_days - count,

        "mean": round(statistics.mean(temperatures), 2),
        "median": round(statistics.median(temperatures), 2),

        "std": round(statistics.stdev(temperatures), 2)
        if count >= 2 else None,

        "min": round(min(temperatures), 2),
        "max": round(max(temperatures), 2),

        "monthly_mean": monthly_mean,

        "hot_days": hot_days,
        "frost_days": frost_days
    }


def process_data(year, data, tavg_method="source"):

    days = sorted(
        [day.copy() for day in data],
        key=lambda d: d["date"]
    )

    if tavg_method == "minmax":

        for day in days:

            if is_valid(day["tmin"]) and is_valid(day["tmax"]):

                day["tavg"] = (
                    day["tmin"] + day["tmax"]
                ) / 2

            else:
                day["tavg"] = None

    valid_days = [
        day for day in days
        if is_valid(day["tavg"])
    ]

    if not valid_days:
        raise ServiceError(
            "NO_DATA",
            "No valid daily average temperatures."
        )

    extremes = get_extreme_days(valid_days)

    return {
        "tavg_method": tavg_method,

        "hottest_day": extremes["hottest_day"],
        "coldest_day": extremes["coldest_day"],

        "max_range_day": get_max_range_day(days),

        "stats": calculate_stats(
            year,
            days,
            valid_days
        )
    }