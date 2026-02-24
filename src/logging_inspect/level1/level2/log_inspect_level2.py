import logging

logger = logging.getLogger(__name__)


def logging_inspect():
    logger.debug("This is a debug message from level2.")
    logger.info("This is an info message from level2.")
    logger.warning("This is a warning message from level2.")
    logger.error("This is an error message from level2.")
    logger.critical("This is a critical message from level2.")
