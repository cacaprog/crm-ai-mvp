from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from src.models import Contact


async def find_contact_by_name_or_email(db: AsyncSession, query: str) -> Contact | None:
    result = await db.execute(
        select(Contact).where(
            or_(
                Contact.name.ilike(f"%{query}%"),
                Contact.email.ilike(f"%{query}%"),
            )
        ).limit(1)
    )
    return result.scalar_one_or_none()


async def create_contact(db: AsyncSession, **kwargs) -> Contact:
    contact = Contact(**kwargs)
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact


async def list_contacts(db: AsyncSession) -> list[Contact]:
    result = await db.execute(select(Contact).order_by(Contact.name))
    return list(result.scalars().all())
