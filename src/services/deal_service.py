from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload

from src.models import Activity, ActivityType, Contact, Deal, DealStage

# Days before a deal in a given stage is considered stagnant
STAGNATION_THRESHOLDS: dict[DealStage, int] = {
    DealStage.lead: 7,
    DealStage.discovery: 7,
    DealStage.validation: 10,
    DealStage.scoping: 14,
    DealStage.proposal: 7,
    DealStage.legal: 10,
}

OPEN_STAGES = [
    DealStage.lead,
    DealStage.discovery,
    DealStage.validation,
    DealStage.scoping,
    DealStage.proposal,
    DealStage.legal,
]


async def get_deal_with_context(db: AsyncSession, deal_id: int) -> Deal | None:
    result = await db.execute(
        select(Deal)
        .options(
            selectinload(Deal.contact),
            selectinload(Deal.owner),
            selectinload(Deal.activities),
            selectinload(Deal.tasks),
        )
        .where(Deal.id == deal_id)
    )
    return result.scalar_one_or_none()


async def list_open_deals(db: AsyncSession) -> list[Deal]:
    result = await db.execute(
        select(Deal)
        .options(selectinload(Deal.contact), selectinload(Deal.owner))
        .where(Deal.stage.in_(OPEN_STAGES))
        .order_by(Deal.updated_at)
    )
    return list(result.scalars().all())


async def find_deal_by_contact_query(db: AsyncSession, query: str) -> Deal | None:
    """Find an open deal by contact name or company name (fuzzy)."""
    result = await db.execute(
        select(Deal)
        .join(Deal.contact)
        .options(selectinload(Deal.contact), selectinload(Deal.owner))
        .where(
            Deal.stage.in_(OPEN_STAGES),
            or_(
                Contact.name.ilike(f"%{query}%"),
                Contact.company.ilike(f"%{query}%"),
            ),
        )
        .limit(1)
    )
    return result.scalar_one_or_none()


async def update_deal_stage(db: AsyncSession, deal: Deal, new_stage: DealStage) -> Deal:
    deal.stage = new_stage
    deal.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(deal)
    return deal


async def log_activity(
    db: AsyncSession,
    deal_id: int,
    activity_type: ActivityType,
    content: str,
    created_by: int | None = None,
) -> Activity:
    activity = Activity(
        deal_id=deal_id,
        type=activity_type,
        content=content,
        created_by=created_by,
    )
    db.add(activity)
    await db.commit()
    await db.refresh(activity)
    return activity


async def get_stagnant_deals(db: AsyncSession) -> list[tuple[Deal, int]]:
    """Returns list of (deal, days_stagnant) for deals past their stage threshold."""
    deals = await list_open_deals(db)
    now = datetime.utcnow()
    stagnant = []
    for deal in deals:
        threshold = STAGNATION_THRESHOLDS.get(deal.stage)
        if threshold is None:
            continue
        days = (now - deal.updated_at).days
        if days >= threshold:
            stagnant.append((deal, days))
    return stagnant
