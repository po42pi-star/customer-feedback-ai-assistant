## Как обновлять ассистента (MVP)

### 1) Обновление базы знаний

1. Отредактируйте источник базы знаний в `knowledge_base/knowledge_base.csv` (или поправьте генератор `app/tools/build_kb.py`).
2. Пересоберите PDF (опционально, если вы поддерживаете PDF для передачи):

```bash
python -m app.tools.build_kb
```

3. Переиндексируйте ChromaDB:

```bash
python -m app.tools.ingest_kb
```

### 2) Обновление системного промпта

1. Отредактируйте `docs/system_prompt.md`.
2. Бот читает промпт при старте из `docs/system_prompt.md`. Перезапустите бота.

### 3) Обновление модели

В `.env`:
- `OPENAI_MODEL` — модель для чата (генерация ответов/аналитики)
- `OPENAI_EMBEDDING_MODEL` — модель эмбеддингов

После смены `OPENAI_EMBEDDING_MODEL` рекомендуется переиндексировать ChromaDB.

### 4) Загрузка больших PDF в ChromaDB

Для больших баз знаний (100+ страниц) используйте парсер PDF с чанкированием:

1. Раскомментируйте `langchain`, `PyPDF2`, `tiktoken` в `requirements.txt` и установите зависимости:

```bash
pip install -r requirements.txt
```

2. Загрузите PDF в ChromaDB:

```bash
# Один файл
python -m app.tools.ingest_pdf ./knowledge_base/manual.pdf

# Все PDF в папке
python -m app.tools.ingest_pdf ./knowledge_base/ --all
```

**Параметры чанкирования** (опционально):
- По умолчанию: чанки по 1000 символов, перекрытие 100
- Для изменения см. `app/tools/pdf_parser.py`

### 5) Очистка локальных данных (если нужно)

- SQLite: удалите файл `data/feedback.sqlite`
- ChromaDB: удалите папку `data/chroma`

