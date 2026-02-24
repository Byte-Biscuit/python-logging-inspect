# Python Logging Inspect — Precise Logging Control Demo

This project demonstrates precise control of Python's logging module and serves as example code for documentation or tutorials about Python logging.

It showcases:

- A composite file handler that combines time-based (daily) rotation with a size limit (e.g. 20 MB) so logs are rotated either at midnight or when the file grows too large.
- A predictable rotation file naming scheme including same-day sequence numbers (e.g. `application.log`, `application.log.2026-02-23`, `application.log.2026-02-23.1`).
- Library-safe logging setup: the package attaches a `NullHandler` by default and only configures real handlers when the host application calls `setup_logging()`.

Key files

- [src/logging_inspect/logger.py](src/logging_inspect/logger.py) — the custom `_SizeAndTimeRotatingHandler` and `setup_logging()` function.
- [src/logging_inspect/inspect.py](src/logging_inspect/inspect.py) — a small runnable demo that exercises different logger levels and behaviors.

Quick start

1. Sync the project environment (this will create a `.venv` automatically):

```powershell
uv sync
```

2. Run the demo:

```powershell
uv run src/logging_inspect/inspect.py
```

The demo will call `setup_logging()` to write logs into `./logs` and will print messages to the console as configured.

Usage notes

- As a library, `logging_inspect` does not configure handlers on import. Call `setup_logging()` from the host application to enable file and console handlers.
- The file handler rotates at midnight and also when the current log file exceeds the configured size. When multiple rotations occur on the same day, sequence numbers are appended to the filename to avoid overwriting.

Customization

Edit logging defaults near the top of [src/logging_inspect/logger.py](src/logging_inspect/logger.py) to change the log file name, max size, backup count, and output format.

License

This repository is provided as example code for educational purposes.
