from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from src.models import User, UserRole


async def get_or_create_user(db: AsyncSession, telegram_id: str, name: str) -> tuple[User, bool]:
    """Returns (user, is_new). First user becomes admin."""
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user:
        return user, False

    count_result = await db.execute(select(func.count()).select_from(User))
    count = count_result.scalar_one()
    role = UserRole.admin if count == 0 else UserRole.member

    user = User(telegram_id=telegram_id, name=name, role=role)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user, True


async def get_user_by_telegram_id(db: AsyncSession, telegram_id: str) -> User | None:
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()
