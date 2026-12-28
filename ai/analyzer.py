"""AI financial insights analyzer backed by verified SQLAlchemy snapshots."""

import json
from google import genai
from google.genai import types
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ai.prompts import INSIGHTS_SYSTEM_PROMPT
from config.settings import GEMINI_API_KEY, GEMINI_MODEL
from database.models import AIInsight
from utils.calculations import build_financial_snapshot
from utils.helpers import get_currency_symbol

VALID_TYPES = {"warning", "saving", "trend", "budget"}


class InsightItem(BaseModel):
    insight: str
    insight_type: str


def generate_and_save_insights(
    db: Session, user_id: int, year: int, month: int, currency_code: str
) -> tuple[list[dict], str]:
    snapshot = build_financial_snapshot(db, user_id, year, month, currency_code)
    if snapshot["current_month_totals"]["count"] == 0:
        return [], "Add at least one transaction for this month before generating insights."

    if not GEMINI_API_KEY:
        return [], "GEMINI_API_KEY is not configured in .env."

    symbol = get_currency_symbol(currency_code)
    prompt = (
        f"Use currency symbol '{symbol}' for all money amounts.\n"
        f"Verified financial data:\n{json.dumps(snapshot)}"
    )

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=INSIGHTS_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=list[InsightItem],
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            return [], "Gemini returned an empty response."

        items = json.loads(raw_text)
        if not isinstance(items, list) or len(items) == 0:
            return [], "Unexpected insights format from Gemini."

        db.execute(
            delete(AIInsight).where(
                AIInsight.user_id == user_id,
                AIInsight.year == year,
                AIInsight.month == month,
            )
        )

        saved: list[dict] = []
        for entry in items[:4]:
            text = str(entry.get("insight", "")).strip()
            kind = str(entry.get("insight_type", "trend")).strip().lower()
            if kind not in VALID_TYPES:
                kind = "trend"
            if text:
                row = AIInsight(
                    user_id=user_id,
                    insight=text,
                    insight_type=kind,
                    month=month,
                    year=year,
                )
                db.add(row)
                saved.append({"insight": text, "insight_type": kind})

        db.commit()
        return saved, ""
    except json.JSONDecodeError:
        return [], "Received invalid JSON from Gemini while analyzing spending."
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            return [], "Gemini API quota exceeded. Please try again later."
        if "403" in msg or "API_KEY_INVALID" in msg:
            return [], "Invalid GEMINI_API_KEY. Please check your .env file."
        return [], "AI insight generation is temporarily unavailable."


def list_insights(db: Session, user_id: int, year: int, month: int) -> list[dict]:
    rows = db.scalars(
        select(AIInsight)
        .where(
            AIInsight.user_id == user_id,
            AIInsight.year == year,
            AIInsight.month == month,
        )
        .order_by(AIInsight.id.asc())
    ).all()
    return [{"id": r.id, "insight": r.insight, "insight_type": r.insight_type} for r in rows]
