# logger.py

import os

from datetime import datetime


class Logger:

    @staticmethod
    def write(message):

        os.makedirs(
            "logs",
            exist_ok=True
        )

        date_string = datetime.now().strftime(
            "%Y-%m-%d"
        )

        filename = f"logs/{date_string}.log"

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        with open(filename, "a") as file:

            file.write(
                f"[{timestamp}] {message}\n"
            )


    @staticmethod
    def inspection(
            result,
            confidence,
            cycle_time
    ):

        msg = (
            f"Result={result} "
            f"Confidence={confidence:.2f}% "
            f"CycleTime={cycle_time:.3f}s"
        )

        Logger.write(msg)
