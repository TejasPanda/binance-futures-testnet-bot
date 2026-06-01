import logging
import os


def setup_logging(log_file: str = "logs/trading_bot.log") -> logging.Logger:
    """Configure structured logging for the trading bot."""
    parent = os.path.dirname(log_file)

    if parent:
        os.makedirs(parent, exist_ok=True)

    logger = logging.getLogger("trading_bot")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    logger.propagate = False
    logger.info("Logging initialized. Writing to %s", log_file)
    return logger


def get_logger() -> logging.Logger:
    return logging.getLogger("trading_bot")
