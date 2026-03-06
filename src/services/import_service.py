import csv
import io
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.models import Contact, Deal, DealStage


async def import_contacts_csv(db: AsyncSession, csv_content: str) -> tuple[int, list[str]]:
    """
    Import contacts from CSV string.
    Required column: name
    Optional columns: email, company, role, phone, linkedin_url
    Returns (count_imported, list_of_errors).
    """
    reader = csv.DictReader(io.StringIO(csv_content))
    imported = 0
    errors: list[str] = []

    for i, row in enumerate(reader, start=2):  # row 1 is header
        name = (row.get("name") or "").strip()
        if not name:
            errors.append(f"Row {i}: missing required field 'name'")
            continue
        contact = Contact(
            name=name,
            email=(row.get("email") or "").strip() or None,
            company=(row.get("company") or "").strip() or None,
            role=(row.get("role") or "").strip() or None,
            phone=(row.get("phone") or "").strip() or None,
            linkedin_url=(row.get("linkedin_url") or "").strip() or None,
        )
        db.add(contact)
        imported += 1

    if imported:
        await db.commit()
    return imported, errors


async def import_deals_csv(
    db: AsyncSession, csv_content: str, owner_id: int
) -> tuple[int, list[str]]:
    """
    Import deals from CSV string.
    Required columns: contact_email, stage
    Optional columns: value, observations, product_description
    Returns (count_imported, list_of_errors).
    """
    reader = csv.DictReader(io.StringIO(csv_content))
    imported = 0
    errors: list[str] = []

    for i, row in enumerate(reader, start=2):
        contact_email = (row.get("contact_email") or "").strip()
        stage_str = (row.get("stage") or "lead").strip().lower()

        try:
            stage = DealStage(stage_str)
        except ValueError:
            errors.append(f"Row {i}: invalid stage '{stage_str}'. Valid: {[s.value for s in DealStage]}")
            continue

        result = await db.execute(select(Contact).where(Contact.email == contact_email))
        contact = result.scalar_one_or_none()
        if not contact:
            errors.append(f"Row {i}: no contact found with email '{contact_email}'")
            continue

        value = None
        raw_value = (row.get("value") or "").strip()
        if raw_value:
            try:
                value = float(raw_value)
            except ValueError:
                errors.append(f"Row {i}: invalid value '{raw_value}' (must be a number)")
                continue

        deal = Deal(
            contact_id=contact.id,
            owner_id=owner_id,
            stage=stage,
            value=value,
            observations=(row.get("observations") or "").strip() or None,
            product_description=(row.get("product_description") or "").strip() or None,
        )
        db.add(deal)
        imported += 1

    if imported:
        await db.commit()
    return imported, errors
