from sqlalchemy import select

from src.models import User
from src.services.deal_service import get_stagnant_deals
from src.telegram.sender import send_message


async def check_deal_health() -> None:
    """
    Called by APScheduler after the morning briefing.
    Sends stagnation alerts to deal owners.
    """
    from src.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        stagnant = await get_stagnant_deals(db)
        if not stagnant:
            return

        # Group alerts by deal owner
        by_owner: dict[int, list[tuple]] = {}
        for deal, days in stagnant:
            by_owner.setdefault(deal.owner_id, []).append((deal, days))

        for owner_id, items in by_owner.items():
            result = await db.execute(select(User).where(User.id == owner_id))
            owner = result.scalar_one_or_none()
            if not owner:
                continue
            lines = ["Deal health alert:"]
            for deal, days in items:
                name = deal.contact.name if deal.contact else "?"
                company = deal.contact.company or ""
                lines.append(
                    f"  - {name} / {company} ({deal.stage.value}) — {days} days without update"
                )
            try:
                await send_message(owner.telegram_id, "\n".join(lines))
            except Exception as e:
                print(f"Alert send failed for user {owner_id}: {e}")
