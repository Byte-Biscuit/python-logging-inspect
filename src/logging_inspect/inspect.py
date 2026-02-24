import logging
from pathlib import Path
from logging_inspect.level1 import log_inspect_level1
from logging_inspect.level1.level2 import log_inspect_level2
from logging_inspect.level1.level2.level3 import log_inspect_level3
from logging_inspect.logger import setup_logging
import time


logger = logging.getLogger("logging_inspect.inspect")

if __name__ == "__main__":
    # Core practice: avoid log configuration leaking into host applications
    # When publishing a package, configuring handlers, formatters and levels
    # (for example via setup_logging) must be placed under if __name__ == "__main__":
    # This ensures importing logging_inspect in other projects won't run this setup
    # and therefore won't pollute the host application's logging configuration.
    setup_logging(level=logging.DEBUG, log_dir=Path("./logs"))
    # Log everything
    log_inspect_level1.logging_inspect()
    log_inspect_level2.logging_inspect()
    log_inspect_level3.logging_inspect()

    # Emit only WARNING and above
    logger.info("--" * 20 + " Set logging level to WARNING " + "-" * 20)
    logging.getLogger("logging_inspect").setLevel(logging.WARNING)
    log_inspect_level1.logging_inspect()
    log_inspect_level2.logging_inspect()
    log_inspect_level3.logging_inspect()

    # Disable level2 logger
    logger.warning("--" * 20 + " Disable level2 loggers " + "-" * 20)
    logging.getLogger("logging_inspect.level1.level2.log_inspect_level2").disabled = (
        True
    )
    log_inspect_level1.logging_inspect()
    log_inspect_level2.logging_inspect()  # 不输出任何日志
    log_inspect_level3.logging_inspect()  # Still emits logs because it's a child of level2; disabling level2 does not affect children

    # Control child modules' logging level via their parent logger
    logger.warning("--" * 20 + " Set level2 parent logger to ERROR " + "-" * 20)
    # 恢复之前禁用的 level2
    logging.getLogger("logging_inspect.level1.level2.log_inspect_level2").disabled = (
        False
    )
    # 设置父级 logger 的级别为 ERROR
    logging.getLogger("logging_inspect.level1.level2").setLevel(logging.ERROR)
    log_inspect_level1.logging_inspect()
    log_inspect_level2.logging_inspect()  # 只输出 ERROR 及以上级别日志
    log_inspect_level3.logging_inspect()  # Only emits ERROR and above because it inherits the parent's level

    # Test global control via the Root Logger
    logger.error("--" * 20 + " Set Root Logger to CRITICAL " + "-" * 20)
    # 恢复 level2 的级别为 NOTSET，让它继续向上继承
    logging.getLogger("logging_inspect.level1.level2").setLevel(logging.NOTSET)
    # 恢复 logging_inspect 的级别为 NOTSET
    logging.getLogger("logging_inspect").setLevel(logging.NOTSET)
    # 获取 Root Logger 并设置为 CRITICAL
    logging.getLogger().setLevel(logging.CRITICAL)

    log_inspect_level1.logging_inspect()  # 只输出 CRITICAL
    log_inspect_level2.logging_inspect()  # 只输出 CRITICAL
    log_inspect_level3.logging_inspect()  # 只输出 CRITICAL

    # Keep level3's CRITICAL messages
    time.sleep(10)
