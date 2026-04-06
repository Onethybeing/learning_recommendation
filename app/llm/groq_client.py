from groq import AsyncGroq
from app.config import get_settings

async def generate_step_message(
    student_name: str,
    dost_type: str,
    chapter: str,
    reasoning: str
) -> str:
    settings = get_settings()
    client = AsyncGroq(api_key=settings.groq_api_key)
    prompt = (
        f"You are a friendly JEE/NEET study coach.\n"
        f"Student: {student_name}\n"
        f"Task: {dost_type} on {chapter}\n"
        f"Reason: {reasoning}\n\n"
        "Write exactly 2 sentences: one acknowledging the challenge, one with specific action.\n"
        "Do NOT use generic phrases like 'keep it up' or 'you can do it'.\n"
        f"Be specific to {chapter} and {dost_type}."
    )

    resp = await client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=120,
        temperature=0.7
    )
    return resp.choices[0].message.content.strip()
