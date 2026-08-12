"""CLI entry: `python -m app.workers.run [--once] [--poll N]`.

Starts the orchestrator worker (and scheduler, if enabled). Ctrl-C stops cleanly.
"""

from __future__ import annotations

import argparse
import logging

from app.config.settings import settings
from app.workers.orchestrator import OrchestratorWorker


def main() -> None:
    parser = argparse.ArgumentParser(description="AI-OS orchestrator worker")
    parser.add_argument("--poll", type=float, default=OrchestratorWorker.POLL_SECONDS, help="poll interval (s)")
    parser.add_argument("--once", action="store_true", help="run a single tick and exit")
    args = parser.parse_args()

    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    worker = OrchestratorWorker(poll_seconds=args.poll)

    if args.once:
        worker.tick()
        return

    worker.start()
    if settings.scheduler_enabled:
        from app.scheduler.service import SchedulerService

        scheduler = SchedulerService()
        scheduler.start()
    else:
        logger = logging.getLogger(__name__)
        logger.info("scheduler disabled (scheduler_enabled=false)")

    try:
        while True:
            import time

            time.sleep(60)
    except KeyboardInterrupt:
        worker.stop()
        if settings.scheduler_enabled:
            from app.scheduler.service import SchedulerService

            SchedulerService().stop()


if __name__ == "__main__":
    main()
