from anthropic import AsyncAnthropic

from src.config import get_settings


async def compose_briefing(raw_data: dict) -> str:
    """
    Compose a personalized morning briefing using Claude.

    raw_data keys:
      tasks: list of {description, due}
      calendar_events: list of {summary, start}
      stagnant_deals: list of {deal, days}
      unread_emails: list of {from, subject}
    """
    client = AsyncAnthropic(api_key=get_settings().anthropic_api_key)

    tasks = raw_data.get("tasks", [])
    events = raw_data.get("calendar_events", [])
    stagnant = raw_data.get("stagnant_deals", [])
    emails = raw_data.get("unread_emails", [])

    prompt = (
        "You are a CRM assistant. Write a concise morning briefing in plain text "
        "(no markdown headers, use dashes and newlines). Start with 'Good morning!'.\n\n"
        f"Calendar events today ({len(events)}):\n"
        + "\n".join(f"  - {e.get('summary')} at {e.get('start')}" for e in events)
        + f"\n\nTasks due today ({len(tasks)}):\n"
        + "\n".join(f"  - {t.get('description')}" + (f" (due {t.get('due')})" if t.get("due") else "") for t in tasks)
        + f"\n\nStagnant deals ({len(stagnant)}):\n"
        + "\n".join(f"  - {s.get('deal')} — {s.get('days')} days without update" for s in stagnant)
        + f"\n\nUnread emails from contacts ({len(emails)}):\n"
        + "\n".join(f"  - From {e.get('from')}: {e.get('subject')}" for e in emails)
        + "\n\nBe brief and actionable. Prioritize the most important items."
    )

    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text
