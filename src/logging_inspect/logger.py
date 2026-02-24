"""
Logger module
- Daily rotation (TimedRotatingFileHandler)
- Create a new file automatically when a single file exceeds 20MB (size-based rotation)
- Output to both file and console
- Format similar to Java logback: time [LEVEL] filename:line - message

Rotation file naming rules:
    application.log                  ← current writing file
    application.log.2026-02-23       ← first rotation of the day (size or day rollover)
    application.log.2026-02-23.1     ← second rotation on the same day
    application.log.2026-02-23.2     ← third rotation on the same day
"""

import logging
import os
import time
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

# ------------------------------------------------------------------ #
#  Log configuration (modify here if needed)
# ------------------------------------------------------------------ #
LOG_FILE_NAME = "application.log"  # 日志文件名
LOG_MAX_BYTES = 20 * 1024 * 1024  # 单文件最大 20 MB
LOG_BACKUP_COUNT = 30  # 保留最近 30 天（或 30 个滚动文件）
LOG_LEVEL = logging.DEBUG  # 全局最低级别
LOG_FORMAT = (
    "%(asctime)s.%(msecs)03d "
    "[%(levelname)-8s] "
    "%(filename)s:%(lineno)d - "
    "%(message)s"
)
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
# ------------------------------------------------------------------ #


class _SizeAndTimeRotatingHandler(TimedRotatingFileHandler):
    """
    Adds a size limit on top of TimedRotatingFileHandler (daily rotation).

    Performance note
    ---------------
    emit() uses self.stream.tell() to get the current write offset:
        - tell() reads the offset from the OS file descriptor cache and is a pure in-memory operation
        - no disk I/O, single call cost ~50-200 ns, negligible for throughput
        - compared to os.path.getsize() which requires a stat() syscall and is 10-100x slower
    """

    def __init__(self, filename: str, max_bytes: int = LOG_MAX_BYTES, **kwargs):
        super().__init__(filename, **kwargs)
        self.max_bytes = max_bytes

    # ---------- Core: size + time dual-trigger ---------- #
    def emit(self, record: logging.LogRecord) -> None:
        """
        Check file size before writing; if it exceeds the threshold, rotate first then write.
        self.stream.tell() is an in-memory operation and very fast.
        """
        try:
            if self.stream and self.stream.tell() >= self.max_bytes:
                self.doRollover()
        except Exception:
            pass  # 滚动失败不影响日志写入
        super().emit(record)

    # ---------- Rollover: handle multiple rotations on the same day ---------- #
    def doRollover(self) -> None:
        """
        Override rollover logic to append a sequence number when multiple rotations occur on the same day.

        Time-based rollover (next day): application.log → application.log.2026-02-23
        Size-based rollover (same day): application.log → application.log.2026-02-23.1 / .2 ...
        """
        # 1. Close current stream
        if self.stream:
            self.stream.close()
            self.stream = None  # type: ignore[assignment]

        # 2. Compute target filename (time suffix)
        current_time = int(time.time())
        # rolloverAt 是下一次时间滚动的时间戳，减去 interval 得到本周期开始时间
        time_tuple = time.localtime(self.rolloverAt - self.interval)
        time_suffix = time.strftime(self.suffix, time_tuple)
        base_name = (
            self.baseFilename + "." + time_suffix
        )  # e.g. application.log.2026-02-23

        # 3. If a file with the same name exists, append a sequence number
        target_name = base_name
        seq = 1
        while os.path.exists(target_name):
            target_name = f"{base_name}.{seq}"
            seq += 1

        # 4. Rename current log file
        if os.path.exists(self.baseFilename):
            os.rename(self.baseFilename, target_name)

        # 5. Delete expired backups (older than backupCount)
        self._delete_old_backups()

        # 6. Reopen a new log file
        self.stream = self._open()

        # 7. Update next rollover time only if we actually passed the rollover time
        if current_time >= self.rolloverAt:
            self.rolloverAt = self.computeRollover(current_time)

    def _delete_old_backups(self) -> None:
        """Delete old backup files exceeding backupCount (sorted by modification time)."""
        log_dir = Path(self.baseFilename).parent
        base = Path(self.baseFilename).name
        # 匹配所有滚动文件：application.log.YYYY-MM-DD 或 application.log.YYYY-MM-DD.N
        backups = sorted(
            log_dir.glob(f"{base}.*"),
            key=lambda p: p.stat().st_mtime,
        )
        # 保留最新的 backupCount 个，多余的删除
        for old_file in backups[: max(0, len(backups) - self.backupCount)]:
            old_file.unlink(missing_ok=True)


# ------------------------------------------------------------------ #
#  Library root name (common parent for all submodule loggers)
# ------------------------------------------------------------------ #
_LIB_ROOT = "logging_inspect"

# When the library is initialized, attach a NullHandler to the root logger.
# This is the official recommendation for libraries:
#   - NullHandler prevents the "No handlers could be found" warnings
#   - Avoid configuring real handlers here to prevent polluting the host application's logging
logging.getLogger(_LIB_ROOT).addHandler(logging.NullHandler())


# ------------------------------------------------------------------ #
#  setup_logging：供使用方（外部项目）在启动时调用一次
# ------------------------------------------------------------------ #
def setup_logging(
    level: int = LOG_LEVEL,
    log_dir: Path | None = None,
    log_file_name: str = LOG_FILE_NAME,
    max_bytes: int = LOG_MAX_BYTES,
    backup_count: int = LOG_BACKUP_COUNT,
    enable_console: bool = True,
) -> None:
    """
    Configure the library's logging output. Call once at application startup.

    Parameters
    ----------
    level : int
        The logging level for the library, default is DEBUG.
        To override a single module: logging.getLogger("lagent.images").setLevel(logging.ERROR)
    log_dir : Path | None
        Directory for log files. If None, use LOGS_DIR from config.py.
    log_file_name : str
        Log filename, default is "application.log".
    max_bytes : int
        Maximum bytes per file, default 20MB.
    backup_count : int
        Number of rotated files to keep, default 30.
    enable_console : bool
        Whether to also output to console, default True.

    Example
    -------
    # In the host application's main.py
    from lagent.logger import setup_logging
    import logging

    setup_logging(level=logging.DEBUG, log_dir=Path("./logs"))

    # Lower only the lagent.images module to ERROR
    logging.getLogger("lagent.images").setLevel(logging.ERROR)
    """
    root_logger = logging.getLogger(_LIB_ROOT)

    # Prevent adding handlers multiple times when called repeatedly
    if any(not isinstance(h, logging.NullHandler) for h in root_logger.handlers):
        return

    root_logger.setLevel(level)
    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    if log_dir is None:
        log_dir = Path("./logs")

    log_file = log_dir / log_file_name
    if not log_file.parent.exists():
        log_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = _SizeAndTimeRotatingHandler(
        filename=str(log_file),
        max_bytes=max_bytes,
        when="midnight",
        interval=1,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # ---- Console Handler ---- #
    if enable_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # propagate=False：不再向上传播到 root logger，避免重复输出
    root_logger.propagate = False
