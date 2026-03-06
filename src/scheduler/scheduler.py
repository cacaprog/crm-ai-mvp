from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


def start_scheduler() -> None:
    from src.scheduler.briefing import send_daily_briefings
    from src.scheduler.alerts import check_deal_health
    from src.scheduler.meeting_prep import send_meeting_preps  # Task 11 — imported lazily

    scheduler = get_scheduler()

    scheduler.add_job(
        send_daily_briefings,
        CronTrigger(hour=9, minute=0),
        id="daily_briefing",
        replace_existing=True,
    )
    scheduler.add_job(
        check_deal_health,
        CronTrigger(hour=9, minute=30),
        id="deal_health",
        replace_existing=True,
    )
    scheduler.add_job(
        send_meeting_preps,
        CronTrigger(minute="*/30"),
        id="meeting_prep",
        replace_existing=True,
    )
    scheduler.start()


def stop_scheduler() -> None:
    scheduler = get_scheduler()
    if scheduler.running:
        scheduler.shutdown(wait=False)
