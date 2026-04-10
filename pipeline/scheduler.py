from apscheduler.schedulers.blocking import BlockingScheduler

from pipeline.main_pipeline import run_pipeline
from utils.logger import get_logger

logger = get_logger("pipeline_scheduler")


def start_scheduler(interval_hours: int = 24) -> None:
    logger.info(f"Scheduler booting (interval {interval_hours}h)")
    run_pipeline(sample_mode=None)

    scheduler = BlockingScheduler()
    scheduler.add_job(run_pipeline, "interval", hours=interval_hours, max_instances=1)
    logger.info("Scheduler registered pipeline run")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped by user")
