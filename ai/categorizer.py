"""AI-powered expense categorization using the official google-genai SDK."""

import json
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from ai.prompts import CATEGORIZER_SYSTEM_PROMPT
from config.settings import EXPENSE_CATEGORIES, GEMINI_API_KEY, GEMINI_MODEL


class ExpenseCategoryPrediction(BaseModel):
    category: str = Field(description="Exact category from allowed list")
    reason: str = Field(description="Short one-sentence reason")
    confidence: str = Field(description="high, medium, or low")


def _get_client() -> tuple[genai.Client | None, str]:
    if not GEMINI_API_KEY:
        return None, "GEMINI_API_KEY is not set in your .env file. You can still select a category manually."
    try:
        return genai.Client(api_key=GEMINI_API_KEY), ""
    except Exception as exc:
        return None, f"Could not initialize Gemini client: {exc}"


def categorize_expense(description: str, amount: float | None = None, notes: str = "") -> tuple[dict | None, str]:
    """Predict expense category returning (result_dict, error_message)."""
    clean_desc = description.strip()
    if len(clean_desc) < 2:
        return None, "Please enter an expense description first."

    client, err = _get_client()
    if err or client is None:
        return None, err

    lines = [
        f"Allowed categories: {', '.join(EXPENSE_CATEGORIES)}",
        f"Description: {clean_desc}",
    ]
    if amount and amount > 0:
        lines.append(f"Amount: {amount}")
    if notes.strip():
        lines.append(f"Notes: {notes.strip()}")

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents="\n".join(lines),
            config=types.GenerateContentConfig(
                system_instruction=CATEGORIZER_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=ExpenseCategoryPrediction,
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            return None, "Gemini returned an empty response. Please choose a category manually."

        parsed = json.loads(raw_text)
        category = parsed.get("category", "")
        if category not in EXPENSE_CATEGORIES:
            return None, "AI returned an unrecognized category. Please select one manually."

        return {
            "category": category,
            "reason": str(parsed.get("reason", "Matched based on expense description.")),
            "confidence": str(parsed.get("confidence", "medium")),
        }, ""
    except json.JSONDecodeError:
        return None, "Received invalid JSON from Gemini. Please select a category manually."
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            return None, "Gemini API quota exceeded. Try again later or select manually."
        if "403" in msg or "API_KEY_INVALID" in msg:
            return None, "Invalid GEMINI_API_KEY. Please check your .env file."
        return None, "AI categorization is temporarily unavailable. You can continue manually."
