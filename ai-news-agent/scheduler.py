import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from config import config
from main import run_pipeline

# Configure basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

def parse_schedule_time(time_str: str):
    """Parse HH:MM string into hour and minute ints."""
    try:
        parts = time_str.split(":")
        hour = int(parts[0])
        minute = int(parts[1])
        return hour, minute
    except Exception as e:
        logger.error(f"Failed to parse SCHEDULE_TIME '{time_str}': {e}. Using default 08:00.")
        return 8, 0

async def scheduled_job():
    """The job to execute daily."""
    logger.info("Executing scheduled AI News Pipeline...")
    try:
        await run_pipeline(dry_run=False)
        logger.info("Scheduled job completed successfully.")
    except Exception as e:
        logger.error(f"Scheduled job failed: {e}")

def main():
    """Start the APScheduler for daily background execution."""
    logger.info("Initializing AI News Scheduler...")
    
    try:
        config.validate_keys()
    except ValueError as e:
        logger.error(f"Configuration Error: {e}")
        logger.error("Please configure your .env file before starting the scheduler.")
        return
        
    hour, minute = parse_schedule_time(config.schedule_time)
    timezone = config.timezone
    
    scheduler = AsyncIOScheduler()
    
    trigger = CronTrigger(
        hour=hour,
        minute=minute,
        timezone=timezone
    )
    
    scheduler.add_job(
        scheduled_job,
        trigger=trigger,
        id="daily_ai_news",
        name=f"Daily AI News Run at {hour:02d}:{minute:02d} {timezone}",
        replace_existing=True
    )
    
    logger.info(f"Scheduler started. Next run scheduled at {hour:02d}:{minute:02d} ({timezone}).")
    logger.info("Press Ctrl+C to exit.")
    
    scheduler.start()
    
    # Keep the main thread alive for AsyncIOScheduler
    try:
        asyncio.get_event_loop().run_forever()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Shutting down scheduler...")
        scheduler.shutdown()
        logger.info("Scheduler stopped.")

if __name__ == "__main__":
    main()
