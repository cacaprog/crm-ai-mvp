import json

from anthropic import AsyncAnthropic

from src.config import get_settings


async def draft_email(deal_context: str, instruction: str) -> dict:
    """
    Draft an email using Claude based on deal context and instruction.
    Returns {"subject": str, "body": str}.
    """
    client = AsyncAnthropic(api_key=get_settings().anthropic_api_key)
    prompt = (
        "You are a sales assistant. Draft a professional, concise email based on the instruction below.\n\n"
        f"Deal context:\n{deal_context}\n\n"
        f"Instruction: {instruction}\n\n"
        "Respond with ONLY a JSON object in this exact format:\n"
        '{"subject": "...", "body": "..."}\n\n'
        "The body should be professional, personalized, and under 200 words."
    )
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"subject": "Follow-up", "body": text}
