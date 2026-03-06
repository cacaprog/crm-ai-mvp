from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.models import Task


async def create_task(
    db: AsyncSession,
    description: str,
    assigned_to: int,
    deal_id: int | None = None,
    due_date: datetime | None = None,
) -> Task:
    task = Task(
        description=description,
        assigned_to=assigned_to,
        deal_id=deal_id,
        due_date=due_date,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def get_tasks_for_user(
    db: AsyncSession,
    user_id: int,
    due_today: bool = False,
) -> list[Task]:
    query = (
        select(Task)
        .options(selectinload(Task.deal))
        .where(Task.assigned_to == user_id, Task.done.is_(False))
    )
    if due_today:
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        query = query.where(Task.due_date >= today_start, Task.due_date < today_end)
    result = await db.execute(query)
    return list(result.scalars().all())


async def complete_task(db: AsyncSession, task_id: int) -> Task | None:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task:
        task.done = True
        await db.commit()
    return task
