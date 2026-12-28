"""SmartSpend AI Assistant chatbot grounded strictly in real user database records."""

from google import genai
from google.genai import types
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ai.prompts import build_assistant_system_prompt
from config.settings import GEMINI_API_KEY, GEMINI_MODEL
from database.models import ChatMessage
from utils.calculations import build_financial_snapshot
from utils.helpers import get_currency_symbol


def get_chat_history(db: Session, user_id: int, limit: int = 50) -> list[dict]:
    rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.id.asc())
        .limit(limit)
    ).all()
    return [{"id": r.id, "role": r.role, "content": r.content} for r in rows]


def clear_chat_history(db: Session, user_id: int) -> None:
    db.execute(delete(ChatMessage).where(ChatMessage.user_id == user_id))
    db.commit()


def ask_financial_assistant(
    db: Session, user_id: int, question: str, year: int, month: int, currency_code: str
) -> tuple[str | None, str]:
    clean_q = question.strip()
    if len(clean_q) < 2:
        return None, "Please enter a question about your finances."
    if not GEMINI_API_KEY:
        return None, "GEMINI_API_KEY is not configured in .env."

    snapshot = build_financial_snapshot(db, user_id, year, month, currency_code)
    symbol = get_currency_symbol(currency_code)
    system_prompt = build_assistant_system_prompt(snapshot, symbol)

    recent_history = list(
        reversed(
            list(
                db.scalars(
                    select(ChatMessage)
                    .where(ChatMessage.user_id == user_id)
                    .order_by(ChatMessage.id.desc())
                    .limit(8)
                ).all()
            )
        )
    )

    contents: list[types.Content] = []
    for msg in recent_history:
        role = "model" if msg.role == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part(text=msg.content)]))
    contents.append(types.Content(role="user", parts=[types.Part(text=clean_q)]))

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=system_prompt),
        )
        answer = (response.text or "").strip()
        if not answer:
            return None, "SmartSpend AI returned an empty response. Please try again."

        db.add(ChatMessage(user_id=user_id, role="user", content=clean_q))
        db.add(ChatMessage(user_id=user_id, role="assistant", content=answer))
        db.commit()
        return answer, ""
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            return None, "Gemini API quota exceeded. Please try again later."
        if "403" in msg or "API_KEY_INVALID" in msg:
            return None, "Invalid GEMINI_API_KEY. Please check your .env file."
        return None, "SmartSpend AI is temporarily unavailable."
