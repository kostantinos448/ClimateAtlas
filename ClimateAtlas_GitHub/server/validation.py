import math
from datetime import datetime
from server.errors import ServiceError


MIN_YEAR = 1940
MAX_YEAR = datetime.now().year - 1


def validate_request(request):

    # Check if request is a dictionary
    if not isinstance(request, dict):
        raise ServiceError(
            "INVALID_REQUEST",
            "Request must be a JSON object."
        )

    # Check required fields
    if not all(key in request for key in ("year", "lat", "lon")):
        raise ServiceError(
            "INVALID_REQUEST",
            "Missing required fields."
        )

    year = request["year"]
    lat = request["lat"]
    lon = request["lon"]

    # Check data types
    if type(year) is not int:
        raise ServiceError(
            "INVALID_REQUEST",
            "Year must be an integer."
        )

    if type(lat) not in (int, float) or type(lon) not in (int, float):
        raise ServiceError(
            "INVALID_REQUEST",
            "Coordinates must be numbers."
        )

    # Check year range
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise ServiceError(
            "INVALID_YEAR",
            f"Year must be between {MIN_YEAR} and {MAX_YEAR}."
        )

    # Check coordinates
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ServiceError(
            "INVALID_COORDINATES",
            "Coordinates are outside the valid range."
        )

    if not math.isfinite(lat) or not math.isfinite(lon):
        raise ServiceError(
            "INVALID_COORDINATES",
            "Coordinates must be finite."
        )

    return year, lat, lon