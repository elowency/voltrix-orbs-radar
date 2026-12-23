from __future__ import annotations

import logging
import os
import signal
import threading
import time

from radar.main import main

log = logging.getLogger("voltrix.radar.worker")
stop_event = threading.Event()


def _request_shutdown(signum, _frame) -> None:
    log.info("Shutdown signal received (%s); finishing current cycle", signum)
    stop_event.set()


def run_forever(interval_seconds: int = 900) -> None:
    """Run one monitoring cycle immediately, then repeat without overlapping cycles."""
    interval_seconds = max(60, int(interval_seconds))
    log.info("VOLTRIX ORBS RADAR persistent worker starting; interval=%ss", interval_seconds)

    while not stop_event.is_set():
        started = time.monotonic()
        try:
            result = main()
            if result:
                log.warning("Monitoring cycle finished with exit code %s; next cycle remains scheduled", result)
        except Exception:
            log.exception("Unexpected monitoring cycle failure; worker will recover on the next cycle")

        elapsed = time.monotonic() - started
        delay = max(0.0, interval_seconds - elapsed)
        if not stop_event.is_set():
            log.info("Next monitoring cycle in %.0f seconds", delay)
            stop_event.wait(delay)

    log.info("VOLTRIX ORBS RADAR worker stopped cleanly")


def main_worker() -> int:
    logging.basicConfig(
        level=os.getenv("RADAR_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    signal.signal(signal.SIGTERM, _request_shutdown)
    signal.signal(signal.SIGINT, _request_shutdown)
    interval = os.getenv("RADAR_POLL_INTERVAL_SECONDS", "900")
    try:
        run_forever(int(interval))
    except ValueError:
        log.error("RADAR_POLL_INTERVAL_SECONDS must be an integer")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main_worker())
