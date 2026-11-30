import socketserver
import json

from server.response import build_response
from server.errors import ServiceError
from server.logger import setup_logger


logger = setup_logger()

HOST = "0.0.0.0"
PORT = 5000
MAX_REQUEST_SIZE = 4096


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


class TemperatureHandler(socketserver.StreamRequestHandler):

    def handle(self):

        client_ip, client_port = self.client_address

        logger.info(
            f"Client connected: {client_ip}:{client_port}"
        )

        try:

            self.connection.settimeout(10)

            # Receive request
            raw_data = self.rfile.readline(
                MAX_REQUEST_SIZE + 1
            )

            if (
                not raw_data
                or len(raw_data) > MAX_REQUEST_SIZE
                or not raw_data.endswith(b"\n")
            ):
                raise ServiceError(
                    "INVALID_REQUEST",
                    "Invalid or incomplete request."
                )

            # Decode JSON
            try:

                request = json.loads(
                    raw_data.decode("utf-8"),
                    parse_constant=reject_constant
                )

            except ValueError:

                raise ServiceError(
                    "INVALID_REQUEST",
                    "Invalid JSON format."
                )

            # Log request
            if isinstance(request, dict):

                logger.info(
                    "Request: year=%r, lat=%r, lon=%r",
                    request.get("year"),
                    request.get("lat"),
                    request.get("lon")
                )

            else:

                logger.warning(
                    "Request is not a JSON object"
                )

            # Process request
            response = build_response(request)

            logger.info(
                f"Request completed in "
                f"{response['elapsed_ms']} ms"
            )

        except ServiceError as error:

            if error.code in (
                "SOURCE_UNAVAILABLE",
                "INTERNAL_ERROR"
            ):

                logger.error(
                    f"{error.code}: {error.message}"
                )

            else:

                logger.warning(
                    f"{error.code}: {error.message}"
                )

            response = error.to_dict()

        except TimeoutError:

            logger.warning("Request timeout")

            response = {
                "status": "error",
                "code": "INVALID_REQUEST",
                "message": "Request timeout."
            }

        except Exception:

            logger.exception("Unexpected internal error")

            response = {
                "status": "error",
                "code": "INTERNAL_ERROR",
                "message": "An internal error occurred."
            }

        # Encode response
        try:

            message = json.dumps(
                response,
                ensure_ascii=False,
                allow_nan=False
            ) + "\n"

            encoded_message = message.encode("utf-8")

        except (ValueError, TypeError):

            logger.exception("JSON encoding failed")

            encoded_message = (
                '{"status":"error",'
                '"code":"INTERNAL_ERROR",'
                '"message":"Response encoding failed."}\n'
            ).encode("utf-8")

        # Send response
        try:

            self.wfile.write(encoded_message)

            logger.info("Response sent")

        except OSError:

            logger.exception("Failed to send response")

        finally:

            logger.info(
                f"Client disconnected: "
                f"{client_ip}:{client_port}"
            )


class TemperatureServer(socketserver.ThreadingTCPServer):

    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":

    with TemperatureServer(
        (HOST, PORT),
        TemperatureHandler
    ) as server:

        logger.info(
            f"Server running on {HOST}:{PORT}"
        )

        try:

            server.serve_forever()

        except KeyboardInterrupt:

            logger.info("Server stopped")
