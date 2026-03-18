from __future__ import annotations

import logging
import csv
from datetime import datetime
from pathlib import Path
import sys

# Добавляем локальную папку vendor в sys.path, чтобы работал сценарий
# с `pip install -r requirements.txt -t vendor`.
ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor"
if VENDOR.exists() and str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
from dotenv import load_dotenv

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import NetworkError, TimedOut
from telegram.request import HTTPXRequest
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from app.config import load_settings
from app.db import connect, init_db, insert_feedback, counts_by_field, fetch_recent_feedback
from app.llm import PROMPT_VERSION, RAGSnippet, classify_feedback, draft_reply, make_client, summarize_analytics
from app.logging_setup import setup_logging
from app.prompts import load_system_prompt
from app.rag import get_collection, search as rag_search
from app.rag_csv import search_csv


logger = logging.getLogger("app.bot")


HELP_TEXT = (
    "Команды:\n"
    "/start — описание\n"
    "/help — помощь\n"
    "/reply <текст> — классифицировать и предложить ответ\n"
    "/save <текст> — сохранить отзыв без генерации ответа\n"
    "/analytics — краткая сводка по последним отзывам\n"
    "/export_csv — выгрузка отзывов в CSV-файл\n\n"
    "Можно также просто отправить сообщение — бот воспримет как /reply."
)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    m = update.effective_message
    if not m:
        return
    try:
        await m.reply_text(
            "Я ассистент для обработки отзывов клиентов: классификация, черновики ответов, RAG по базе знаний и сохранение в SQLite.\n\n"
            + HELP_TEXT
        )
    except (TimedOut, NetworkError) as e:
        logger.warning("Telegram send failed in /start: %s", e)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    m = update.effective_message
    if not m:
        return
    try:
        await m.reply_text(HELP_TEXT)
    except (TimedOut, NetworkError) as e:
        logger.warning("Telegram send failed in /help: %s", e)


def _get_text_arg(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str | None:
    if context.args:
        return " ".join(context.args).strip()
    m = update.effective_message
    if m and getattr(m, "text", None):
        t = m.text.strip()
        # remove command itself if present
        if t.startswith("/reply") or t.startswith("/save"):
            parts = t.split(maxsplit=1)
            if len(parts) == 2:
                return parts[1].strip()
            return None
        return t
    return None


def _update_meta(update: Update) -> dict:
    m = update.effective_message
    u = m.from_user if m else None
    return {
        "telegram_chat_id": int(m.chat_id) if m else None,
        "telegram_user_id": int(u.id) if u else None,
        "telegram_username": u.username if u else None,
        "message_id": int(m.message_id) if m else None,
    }


async def cmd_save(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = _get_text_arg(update, context)
    if not text:
        m = update.effective_message
        if m:
            await m.reply_text("Пришлите текст: /save <отзыв>")
        return

    st = context.application.bot_data["state"]
    conn = st["db_conn"]
    meta = _update_meta(update)
    insert_feedback(conn, raw_text=text, llm_prompt_version=PROMPT_VERSION, **meta)
    m = update.effective_message
    if m:
        try:
            await m.reply_text("Сохранено в базу.")
        except (TimedOut, NetworkError) as e:
            logger.warning("Telegram send failed in /save: %s", e)


async def cmd_reply(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = _get_text_arg(update, context)
    if not text:
        m = update.effective_message
        if m:
            await m.reply_text("Пришлите текст: /reply <отзыв>")
        return

    st = context.application.bot_data["state"]
    client = st["openai_client"]
    model = st["model"]
    embedding_model = st["embedding_model"]
    rag_mode = st["rag_mode"]
    collection = st.get("chroma_collection")
    kb_csv_path = st["kb_csv_path"]
    system_prompt = st["system_prompt"]
    conn = st["db_conn"]

    cls = classify_feedback(client, model=model, text=text)
    hits = []
    snippets: list[RAGSnippet] = []
    if rag_mode == "chroma" and collection is not None:
        hits = rag_search(
            collection=collection,
            openai_client=client,
            embedding_model=embedding_model,
            query=text,
            k=4,
        )
        snippets = [
            RAGSnippet(title=h.title or h.id, content=h.content, source=h.source or "kb", score=h.distance)
            for h in hits
        ]
    else:
        csv_hits = search_csv(kb_csv_path, text, k=4)
        snippets = [
            RAGSnippet(title=h.title or h.id, content=h.content, source=h.source or "kb_csv", score=h.score)
            for h in csv_hits
        ]
    reply = draft_reply(
        client,
        model=model,
        system_prompt=system_prompt,
        customer_text=text,
        classification=cls,
        rag_snippets=snippets,
    )

    meta = _update_meta(update)
    insert_feedback(
        conn,
        raw_text=text,
        sentiment=cls.sentiment,
        topic=cls.topic,
        product=cls.product,
        urgency=cls.urgency,
        extracted_issues=cls.issues,
        suggested_reply=reply,
        rag_used=bool(snippets),
        rag_sources=(
            [{"id": h.id, "title": h.title, "source": h.source, "distance": h.distance} for h in hits]
            if hits
            else [{"title": s.title, "source": s.source, "score": s.score} for s in snippets]
        ),
        llm_model=model,
        llm_prompt_version=PROMPT_VERSION,
        **meta,
    )

    cls_text = (
        f"*Классификация*\n"
        f"- sentiment: `{cls.sentiment}`\n"
        f"- topic: `{cls.topic}`\n"
        f"- product: `{cls.product or '—'}`\n"
        f"- urgency: `{cls.urgency}`\n"
        + (f"- issues: {', '.join(cls.issues)}\n" if cls.issues else "")
    )
    kb_text = ""
    if snippets:
        kb_text = "*RAG источники*\n" + "\n".join([f"- {s.title} (`{s.source}`)" for s in snippets[:4]])

    out = f"{cls_text}\n\n*Черновик ответа*\n{reply}"
    if kb_text:
        out = f"{out}\n\n{kb_text}"

    m = update.effective_message
    if m:
        try:
            await m.reply_text(out, parse_mode=ParseMode.MARKDOWN)
        except (TimedOut, NetworkError) as e:
            logger.warning("Telegram send failed in /reply: %s", e)


async def cmd_analytics(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    st = context.application.bot_data["state"]
    conn = st["db_conn"]
    client = st["openai_client"]
    model = st["model"]

    recent = fetch_recent_feedback(conn, limit=50)
    by_sent = counts_by_field(conn, "sentiment", limit=10)
    by_topic = counts_by_field(conn, "topic", limit=10)
    by_urg = counts_by_field(conn, "urgency", limit=10)

    lines = []
    lines.append("Данные (последние 50 записей):")
    lines.append("Тональность: " + ", ".join([f"{k}={v}" for k, v in by_sent]))
    lines.append("Темы: " + ", ".join([f"{k}={v}" for k, v in by_topic]))
    lines.append("Срочность: " + ", ".join([f"{k}={v}" for k, v in by_urg]))
    lines.append("")
    lines.append("Примеры последних отзывов:")
    for r in recent[:10]:
        t = r.raw_text.replace("\n", " ")
        if len(t) > 160:
            t = t[:157] + "..."
        lines.append(f"- [{r.id}] ({r.sentiment or 'unknown'}/{r.topic or 'unknown'}) {t}")

    ctx = "\n".join(lines)
    summary = summarize_analytics(client, model=model, report_context=ctx)
    m = update.effective_message
    if m:
        try:
            await m.reply_text(summary)
        except (TimedOut, NetworkError) as e:
            logger.warning("Telegram send failed in /analytics: %s", e)


async def cmd_export_csv(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    st = context.application.bot_data["state"]
    conn = st["db_conn"]

    cur = conn.execute(
        """
        SELECT
          id,
          created_at,
          telegram_chat_id,
          telegram_user_id,
          telegram_username,
          message_id,
          sentiment,
          topic,
          product,
          urgency,
          raw_text,
          suggested_reply
        FROM feedback
        ORDER BY id ASC
        """
    )
    rows = cur.fetchall()
    if not rows:
        m = update.effective_message
        if m:
            await m.reply_text("В базе пока нет отзывов для экспорта.")
        return

    from pathlib import Path
    data_dir = Path("data")
    exports_dir = data_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = exports_dir / f"feedback_export_{ts}.csv"

    fieldnames = [
        "id",
        "created_at",
        "telegram_chat_id",
        "telegram_user_id",
        "telegram_username",
        "message_id",
        "sentiment",
        "topic",
        "product",
        "urgency",
        "raw_text",
        "suggested_reply",
    ]

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(
                {
                    "id": r["id"],
                    "created_at": r["created_at"],
                    "telegram_chat_id": r["telegram_chat_id"],
                    "telegram_user_id": r["telegram_user_id"],
                    "telegram_username": r["telegram_username"],
                    "message_id": r["message_id"],
                    "sentiment": r["sentiment"],
                    "topic": r["topic"],
                    "product": r["product"],
                    "urgency": r["urgency"],
                    "raw_text": r["raw_text"],
                    "suggested_reply": r["suggested_reply"],
                }
            )

    m = update.effective_message
    if m:
        try:
            await m.reply_document(
                document=path.open("rb"),
                filename=path.name,
                caption="Экспорт отзывов в CSV для отчётов / BI.",
            )
        except (TimedOut, NetworkError) as e:
            logger.warning("Telegram send failed in /export_csv: %s", e)


async def on_any_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Универсальный обработчик текста (включая channel_post),
    чтобы бот не молчал вне приватного чата.
    """
    m = update.effective_message
    if not m or not getattr(m, "text", None):
        return
    t = m.text.strip()

    if t.startswith("/start"):
        await cmd_start(update, context)
        return
    if t.startswith("/help"):
        await cmd_help(update, context)
        return
    if t.startswith("/analytics"):
        await cmd_analytics(update, context)
        return
    if t.startswith("/export_csv"):
        await cmd_export_csv(update, context)
        return
    if t.startswith("/save"):
        await cmd_save(update, context)
        return
    if t.startswith("/reply"):
        await cmd_reply(update, context)
        return

    # Default behavior: treat any non-command text as /reply
    await cmd_reply(update, context)

def main() -> None:
    load_dotenv()
    s = load_settings()
    setup_logging(s.log_level)

    openai_client = make_client(api_key=s.openai_api_key, base_url=s.openai_base_url)
    system_prompt = load_system_prompt()

    conn = connect(s.sqlite_path)
    init_db(conn)

    from pathlib import Path

    kb_csv_path = Path(__file__).resolve().parents[1] / "knowledge_base" / "knowledge_base.csv"

    rag_mode = s.rag_mode.lower()
    if rag_mode not in {"auto", "chroma", "csv"}:
        rag_mode = "auto"

    collection = None
    if rag_mode in {"auto", "chroma"}:
        try:
            collection = get_collection(s.chroma_path, s.chroma_collection)
            rag_mode = "chroma"
        except Exception:
            collection = None
            rag_mode = "csv"
    else:
        rag_mode = "csv"

    # Увеличиваем таймауты Telegram-запросов: на некоторых сетях sendMessage может
    # периодически зависать/тайм-аутиться.
    request = HTTPXRequest(
        connect_timeout=30.0,
        read_timeout=30.0,
        write_timeout=30.0,
        pool_timeout=30.0,
    )
    app = Application.builder().token(s.telegram_bot_token).request(request).build()
    app.bot_data["state"] = {
        "openai_client": openai_client,
        "model": s.openai_model,
        "embedding_model": s.openai_embedding_model,
        "system_prompt": system_prompt,
        "db_conn": conn,
        "rag_mode": rag_mode,
        "chroma_collection": collection,
        "kb_csv_path": kb_csv_path,
    }

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("reply", cmd_reply))
    app.add_handler(CommandHandler("save", cmd_save))
    app.add_handler(CommandHandler("analytics", cmd_analytics))
    app.add_handler(CommandHandler("export_csv", cmd_export_csv))
    # Универсально обрабатываем текст в личке/группе/канале
    app.add_handler(MessageHandler(filters.TEXT, on_any_text))

    logger.info("Bot started. Polling updates...")
    app.run_polling(
        close_loop=False,
        drop_pending_updates=True,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()

