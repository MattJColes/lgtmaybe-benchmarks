"""Runs a delivery worker until SIGINT or SIGTERM: python -m eventbox."""

from __future__ import annotations

import logging
import os
import signal
import threading

from eventbox.app import build_worker
from eventbox.settings import load_settings


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    worker, stop = build_worker(load_settings(os.environ)), threading.Event()
    signals = {signal.SIGINT, signal.SIGTERM}
    # Blocked here and, by inheritance, in the worker's thread, so only sigwait sees them.
    signal.pthread_sigmask(signal.SIG_BLOCK, signals)
    thread = threading.Thread(target=worker.run, args=(stop,))
    thread.start()
    signal.sigwait(signals)
    stop.set()
    thread.join()


if __name__ == "__main__":
    main()
