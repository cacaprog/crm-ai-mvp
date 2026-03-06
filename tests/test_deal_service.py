import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from src.models import Deal, DealStage
from src.services.deal_service import STAGNATION_THRESHOLDS, get_stagnant_deals


def _make_deal(stage: DealStage, days_old: int) -> Deal:
    deal = MagicMock(spec=Deal)
    deal.stage = stage
    deal.updated_at = datetime.utcnow() - timedelta(days=days_old)
    deal.contact = MagicMock()
    deal.owner = MagicMock()
    return deal


@pytest.mark.asyncio
async def test_stagnant_deal_detected():
    """A deal past its threshold should appear in results."""
    stale = _make_deal(DealStage.proposal, days_old=8)  # threshold = 7
    fresh = _make_deal(DealStage.proposal, days_old=3)

    db = AsyncMock()

    with patch("src.services.deal_service.list_open_deals", return_value=[stale, fresh]):
        results = await get_stagnant_deals(db)

    assert len(results) == 1
    assert results[0][0] is stale
    assert results[0][1] == 8


@pytest.mark.asyncio
async def test_fresh_deal_not_stagnant():
    """A deal within its threshold should NOT appear."""
    fresh = _make_deal(DealStage.scoping, days_old=5)  # threshold = 14

    db = AsyncMock()

    with patch("src.services.deal_service.list_open_deals", return_value=[fresh]):
        results = await get_stagnant_deals(db)

    assert results == []


@pytest.mark.asyncio
async def test_all_stages_have_thresholds_except_closed():
    """Every open stage must have a stagnation threshold defined."""
    from src.services.deal_service import OPEN_STAGES

    for stage in OPEN_STAGES:
        assert stage in STAGNATION_THRESHOLDS, f"Missing threshold for {stage}"


@pytest.mark.asyncio
async def test_closed_deals_not_checked():
    """Closed deals should never appear — they are filtered at DB level, but
    even if passed in they have no threshold so are skipped."""
    closed = _make_deal(DealStage.closed_win, days_old=999)

    db = AsyncMock()

    with patch("src.services.deal_service.list_open_deals", return_value=[closed]):
        results = await get_stagnant_deals(db)

    assert results == []
