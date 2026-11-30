import socket
import json
import argparse
import sys
import time


DEFAULT_PORT = 5000
TIMEOUT = 30


def send_request(host, port, request):

    message = json.dumps(
        request,
        allow_nan=False
    ) + "\n"

    with socket.create_connection(
        (host, port),
        timeout=TIMEOUT
    ) as connection:

        connection.sendall(message.encode("utf-8"))

        deadline = time.monotonic() + TIMEOUT

        data = bytearray()

        while b"\n" not in data:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise TimeoutError("Response timeout.")

            connection.settimeout(remaining)

            chunk = connection.recv(4096)

            if not chunk:
                raise ConnectionError(
                    "Server closed the connection."
                )

            data.extend(chunk)

        line = data.split(b"\n", 1)[0]

        return json.loads(line.decode("utf-8"))


def main():

    parser = argparse.ArgumentParser(
        description="Historical Temperature Client"
    )

    parser.add_argument("host", type=str)
    parser.add_argument("year", type=int)
    parser.add_argument("lat", type=float)
    parser.add_argument("lon", type=float)

    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT
    )

    args = parser.parse_args()

    request = {
        "year": args.year,
        "lat": args.lat,
        "lon": args.lon
    }

    try:

        response = send_request(
            args.host,
            args.port,
            request
        )

        if (
            not isinstance(response, dict)
            or response.get("status") not in ("ok", "error")
        ):
            raise ValueError("Invalid server response.")

        print(json.dumps(response, ensure_ascii=False))

        if response["status"] == "ok":
            return 0

        return 1

    except (OSError, ValueError) as error:

        print(f"Communication error: {error}")

        return 2


if __name__ == "__main__":

    sys.exit(main())