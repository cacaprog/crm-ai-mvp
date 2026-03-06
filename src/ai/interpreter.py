import json

from anthropic import AsyncAnthropic

from src.config import get_settings


def _get_client() -> AsyncAnthropic:
    return AsyncAnthropic(api_key=get_settings().anthropic_api_key)


async def interpret_message(user_message: str, context: str) -> dict:
    """
    Send user message + CRM context to Claude.
    Returns a structured action dict: {action, data, reply}.
    """
    from src.ai.prompts import SYSTEM_PROMPT

    client = _get_client()
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"{context}\n\nUser message: {user_message}",
            }
        ],
    )
    text = response.content[0].text.strip()
    # Strip markdown code fences if Claude wraps in ```json ... ```
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "action": "unknown",
            "data": {},
            "reply": "Sorry, I didn't understand that. Could you rephrase?",
        }
