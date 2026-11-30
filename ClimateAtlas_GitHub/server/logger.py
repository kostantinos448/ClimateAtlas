import logging


def setup_logger():

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s.%(msecs)03d | "
            "%(levelname)s | "
            "%(threadName)s | "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    return logging.getLogger("TemperatureService")
