import logging


logger = logging.getLogger(__name__)


def logging_inspect():
    logger.debug("This is a debug message from level3.")
    logger.info("This is an info message from level3.")
    logger.warning("This is a warning message from level3.")
    logger.error("This is an error message from level3.")
    logger.critical("This is a critical message from level3.")
