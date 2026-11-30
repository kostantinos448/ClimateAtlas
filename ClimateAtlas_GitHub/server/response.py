import time
from datetime import datetime, timezone

from server.validation import validate_request
from server.providers import open_meteo
from server.processing import process_data
from server.errors import ServiceError


def build_response(request):

    start_time = time.perf_counter()

    year, lat, lon = validate_request(request)

    # Select data source
    source = request.get("source", "open-meteo")

    if source == "open-meteo":

        data = open_meteo.fetch_data(year, lat, lon)

    elif source == "meteostat":

        from server.providers import meteostat

        data = meteostat.fetch_data(year, lat, lon)

    else:

        raise ServiceError(
            "INVALID_REQUEST",
            "Unsupported data source."
        )

    # Select average temperature method
    tavg_method = "source"

    if not any(day["tavg"] is not None for day in data):

        tavg_method = "minmax"

    # Calculate statistics
    results = process_data(year, data, tavg_method)

    elapsed_ms = int(
        (time.perf_counter() - start_time) * 1000
    )

    return {
        "status": "ok",
        "year": year,
        "source": source,
        "location": {
            "lat": lat,
            "lon": lon
        },
        **results,
        "elapsed_ms": elapsed_ms,
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds")
    }