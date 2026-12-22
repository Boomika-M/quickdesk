"""Python logging for the API: requests, errors and security events.

Rule: passwords and tokens are never passed to the logger, so they can never
appear in the console or in the log file (*.log is in .gitignore).
"""

import logging

FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging(log_file, level=logging.INFO):
    logger = logging.getLogger("quickdesk")
    logger.setLevel(level)
    # Remove handlers from an earlier call (tests build the app many times).
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter(FORMAT)
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger
