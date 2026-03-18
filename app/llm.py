from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from openai import OpenAI
from pydantic import BaseModel, Field
import json


PROMPT_VERSION = "v1"


class FeedbackClassification(BaseModel):
    sentiment: str = Field(description="positive|neutral|negative|mixed")
    topic: str = Field(description="short topic label, e.g. delivery, quality, support, pricing")
    product: str | None = Field(default=None, description="product or feature if mentioned")
    urgency: str = Field(description="low|medium|high")
    issues: list[str] = Field(default_factory=list, description="extracted issues / problems")


@dataclass(frozen=True)
class RAGSnippet:
    title: str
    content: str
    source: str
    score: float | None = None


def make_client(*, api_key: str, base_url: str) -> OpenAI:
    return OpenAI(api_key=api_key, base_url=base_url)


def classify_feedback(client: OpenAI, *, model: str, text: str) -> FeedbackClassification:
    resp = client.chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты помощник для обработки отзывов клиентов. "
                    "Верни строго JSON по схеме без лишнего текста."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Классифицируй отзыв по тональности и теме, выдели продукт и проблемы.\n\n"
                    f"Отзыв:\n{text}\n\n"
                    "Формат JSON:\n"
                    '{'
                    '"sentiment":"positive|neutral|negative|mixed",'
                    '"topic":"...",'
                    '"product":null,'
                    '"urgency":"low|medium|high",'
                    '"issues":["..."]'
                    '}'
                ),
            },
        ],
        response_format={"type": "json_object"},
    )
    content = resp.choices[0].message.content or "{}"
    return FeedbackClassification.model_validate_json(content)


def draft_reply(
    client: OpenAI,
    *,
    model: str,
    system_prompt: str,
    customer_text: str,
    classification: FeedbackClassification,
    rag_snippets: list[RAGSnippet],
) -> str:
    snippets_text = ""
    if rag_snippets:
        parts: list[str] = []
        for i, s in enumerate(rag_snippets, start=1):
            parts.append(
                f"[{i}] {s.title} (source: {s.source})\n{s.content}".strip()
            )
        snippets_text = "\n\n".join(parts)

    resp = client.chat.completions.create(
        model=model,
        temperature=0.4,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    "Сформируй корректный ответ клиенту на русском, вежливо и по делу.\n"
                    "Учитывай классификацию и базу знаний. Не выдумывай факты.\n\n"
                    f"Отзыв клиента:\n{customer_text}\n\n"
                    f"Классификация (JSON):\n{json.dumps(classification.model_dump(), ensure_ascii=False)}\n\n"
                    + (f"Релевантные фрагменты базы знаний:\n{snippets_text}\n\n" if snippets_text else "")
                    + "Требования к ответу:\n"
                    "- 3–7 предложений\n"
                    "- без обещаний, которые нельзя выполнить\n"
                    "- если не хватает данных, задай 1 уточняющий вопрос\n"
                ),
            },
        ],
    )
    return (resp.choices[0].message.content or "").strip()


def summarize_analytics(
    client: OpenAI,
    *,
    model: str,
    report_context: str,
) -> str:
    resp = client.chat.completions.create(
        model=model,
        temperature=0.3,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты аналитик поддержки. Сформируй краткую сводку по данным. "
                    "Пиши структурировано, без воды."
                ),
            },
            {"role": "user", "content": report_context},
        ],
    )
    return (resp.choices[0].message.content or "").strip()

