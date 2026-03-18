<div align="center">

# 🤖 AI Assistant for Customer Feedback

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-0.6.3-563d7c?style=flat-square)
![RAG](https://img.shields.io/badge/RAG-Retrieval--Augmented--Generation-orange?style=flat-square)
![Vector Database](https://img.shields.io/badge/Vector-Database-red?style=flat-square)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4.1--mini-412991?style=flat-square&logo=openai&logoColor=white)
![ProxyAPI](https://img.shields.io/badge/ProxyAPI-OpenAI--compatible-blue?style=flat-square)
![Telegram Bot](https://img.shields.io/badge/Telegram-Bot-26A5E4?style=flat-square&logo=telegram)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)

**MVP ИИ-ассистента для обработки отзывов клиентов с поддержкой RAG и LLM**

[Описание проекта](#-описание-проекта) • [Технологический стек](#-технологический-стек) • [Архитектура проекта](#%EF%B8%8F-архитектура-проекта) • [Скриншоты](#-скриншоты) • [Установка и настройка](#-установка-и-настройка) • [Структура проекта](#-структура-проекта) • [Детальное описание компонентов](#-детальное-описание-компонентов) • [Команды и использование](#-команды-и-использование) • [Тестирование проекта](#-тестирование-проекта) • [Документация](#-документация-и-материалы) • [Заключение](#-заключение) • [Контакты](#-контакты)

</div>

---

## 📋 Описание проекта

**AI Assistant for Customer Feedback** — это интеллектуальный Telegram-бот для обработки отзывов клиентов, построенный на принципах RAG (Retrieval-Augmented Generation). Проект объединяет возможности языковой модели с базой знаний, обеспечивая точную классификацию отзывов и генерацию корректных ответов.

**Основные возможности**

- 💬 **Telegram-бот** — удобный интерфейс для работы с отзывами
- 🎯 **Классификация отзывов** — тональность (позитивный/нейтральный/негативный), тема, продукт, срочность
- ✍️ **Генерация ответов** — черновики вежливых ответов на основе RAG и классификации
- 📊 **Аналитика** — сводки по отзывам, топ тем, повторяющиеся проблемы
- 💾 **Хранение** — структурированная база в SQLite для дальнейших отчётов
- 🔄 **RAG-система** — ответы на основе корпоративной базы знаний
- 🔄 **Fallback-режим** — автоматический переход на CSV-поиск при недоступности ChromaDB

---

## 🛠 Технологический стек

| Категория | Технологии |
|-----------|------------|
| **Язык программирования** | Python 3.10+ |
| **Telegram API** | python-telegram-bot 21.x |
| **LLM Провайдер** | OpenAI через ProxyAPI |
| **Эмбеддинги** | OpenAI text-embedding-3-small |
| **Векторная база данных** | ChromaDB (опционально) |
| **Хранение данных** | SQLite |
| **Генерация PDF** | ReportLab |
| **Конфигурация** | Dataclasses + python-dotenv |
| **Логирование** | Python logging |

---

## 🏗️ Архитектура проекта

```
┌─────────────────────────────────────────────────────────┐
│                    Telegram Bot                         │
│              (app/bot.py — обработчики)                 │
└─────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────┐
│                   LLM Processing                        │
│         (app/llm.py — классификация, ответы)            │
└─────────────────────────────────────────────────────────┘
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
┌─────────────────────────┐   ┌─────────────────────────┐
│    RAG: ChromaDB        │   │   RAG: CSV Fallback     │
│    (app/rag.py)         │   │   (app/rag_csv.py)      │
└─────────────────────────┘   └─────────────────────────┘
              │                       │
              └───────────┬───────────┘
                          ▼
┌─────────────────────────────────────────────────────────┐
│                   SQLite Storage                        │
│              (app/db.py — таблица feedback)             │
└─────────────────────────────────────────────────────────┘
```

### Поток обработки отзыва

```
User → Telegram Bot
        ↓
   Классификация (sentiment, topic, product, urgency)
        ↓
   RAG-поиск (ChromaDB или CSV)
        ↓
   Генерация черновика ответа (LLM)
        ↓
   Сохранение в SQLite
        ↓
   Отправка результата пользователю
```

---

## 📸 Скриншоты

### Главное меню и `/start`

![Main Menu](docs/images/IMG_start.PNG)

### Примеры обработки отзывов

![Feedback Processing 1](docs/images/IMG_feedback_1.PNG)

![Feedback Processing 2](docs/images/IMG_feedback_2.PNG)

### Аналитика

![Analytics](docs/images/IMG_analytics_1.PNG)

![Analytics](docs/images/IMG_analytics_2.PNG)

> 📌 **Примечание:** остальные скриншоты работы ассистента доступны в папке `docs/images/`

---

## 🚀 Установка и настройка

### Предварительные требования

- Python 3.10 или выше
- Telegram-бот (получите токен у @BotFather)
- API-ключ ProxyAPI (или OpenAI)

### Клонирование репозитория

```bash
git clone https://github.com/ваш-username/customer-feedback-ai-assistant.git
cd ai-assistant-for-customer-feedback
```

### Создание виртуального окружения

```bash
# Вариант A: venv (рекомендуется)
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# Вариант B: vendor (если venv не работает)
pip install -r requirements.txt -t .\vendor
```

> **Примечание:** На Windows + Python 3.12 пакет `chromadb` может требовать Microsoft C++ Build Tools. Если не устанавливается — бот автоматически использует CSV-режим.

### Настройка переменных окружения

```bash
copy .env.example .env
notepad .env
```

### Сборка базы знаний

```bash
# Сгенерировать CSV и PDF
python -m app.tools.build_kb

# Индексировать в ChromaDB (опционально)
python -m app.tools.ingest_kb

# Или загрузить большой PDF
python -m app.tools.ingest_pdf ./knowledge_base/manual.pdf
```

### Запуск бота

```bash
# Вариант A: venv
.\.venv\Scripts\python -m app.bot

# Вариант B: vendor
set PYTHONPATH=vendor
python -m app.bot
```

---

## 📁 Структура проекта

```
ai-assistant-for-customer-feedback/
├── README.md                    # Документация проекта
├── LICENSE                      # Лицензия MIT
├── requirements.txt             # Зависимости проекта
├── .env.example                 # Шаблон переменных окружения
├── .gitignore                   # Исключения для Git
├── app/
│   ├── __init__.py
│   ├── bot.py                   # Точка входа Telegram-бота
│   ├── config.py                # Конфигурация через dataclasses
│   ├── db.py                    # SQLite: таблица feedback
│   ├── llm.py                   # LLM: классификация, ответы, аналитика
│   ├── logging_setup.py         # Настройки логирования
│   ├── prompts.py               # Загрузка системного промпта
│   ├── rag.py                   # ChromaDB RAG
│   ├── rag_csv.py               # CSV Fallback RAG
│   └── tools/
│       ├── __init__.py
│       ├── build_kb.py          # Генерация CSV + PDF базы знаний
│       ├── ingest_kb.py         # Загрузка CSV в ChromaDB
│       ├── ingest_pdf.py        # Загрузка PDF в ChromaDB
│       └── pdf_parser.py        # Парсинг PDF и чанкирование
├── docs/
│   ├── system_prompt.md         # Системный промпт и сценарии
│   ├── update_instructions.md   # Инструкция по обновлению
│   ├── test_dataset_20.md       # 20 тестовых отзывов
│   ├── analytics_report_example.md  # Пример аналитического отчёта
│   └── images/                  # Скриншоты
├── knowledge_base/
│   ├── knowledge_base.csv       # База знаний (CSV)
│   └── knowledge_base.pdf       # База знаний (PDF)
└── data/                        # SQLite и ChromaDB (создаётся при запуске)
```

---

## 📂 Детальное описание компонентов

### Основные модули

**`app/bot.py`** — точка входа Telegram-бота.

- **Команды/обработчики:**
  - `cmd_start` — `/start` (показывает описание и список команд)
  - `cmd_help` — `/help`
  - `cmd_reply` — `/reply <текст>` и обработка "любого текста" как отзыва: классификация → RAG → черновик ответа → сохранение в SQLite
  - `cmd_save` — `/save <текст>` (только сохранить в SQLite без генерации ответа)
  - `cmd_analytics` — `/analytics` (агрегации по SQLite + LLM-сводка)
  - `cmd_export_csv` — `/export_csv` (экспорт таблицы `feedback` в CSV и отправка файла в чат)
  - `on_any_text` — универсальный обработчик `filters.TEXT` (работает в личке/группе/канале), роутит команды и дефолтно вызывает `cmd_reply`
- **RAG режимы:** `RAG_MODE=auto|chroma|csv` (авто пытается Chroma и падает на CSV при недоступности)
- **Сетевые таймауты Telegram:** увеличены через `HTTPXRequest(...)`, чтобы бот не падал на нестабильной сети.

**`app/config.py`** — загрузка настроек из env (`TELEGRAM_BOT_TOKEN`, `OPENAI_*`, `SQLITE_PATH`, `RAG_MODE`, `CHROMA_*`).

**`app/logging_setup.py`** — базовая настройка логов (`setup_logging`).

**`app/prompts.py`** — загрузка системного промпта из `docs/system_prompt.md`.

### LLM / RAG

**`app/llm.py`** — работа с LLM через OpenAI-compatible API (ProxyAPI):
- `classify_feedback` — классификация отзыва (тональность/тема/продукт/срочность/проблемы)
- `draft_reply` — генерация черновика ответа с учётом классификации и RAG-сниппетов
- `summarize_analytics` — генерация краткой сводки по статистике из SQLite
- `PROMPT_VERSION` — версия промпта (сохраняется в SQLite).

**`app/rag.py`** — RAG на ChromaDB (опционально):
- `get_collection` — подключение/создание коллекции Chroma
- `upsert_kb` — загрузка/обновление базы знаний в Chroma (эмбеддинги через ProxyAPI)
- `search` — поиск релевантных фрагментов по эмбеддингам.

**`app/rag_csv.py`** — fallback RAG без Chroma:
- `search_csv` — простая релевантность по пересечению токенов по `knowledge_base/knowledge_base.csv`.

### Хранение и аналитика

**`app/db.py`** — SQLite:
- `init_db` — создаёт таблицу `feedback` и индексы
- `insert_feedback` — сохранение отзыва, классификации, ответа и RAG-источников
- `fetch_recent_feedback` — последние записи
- `counts_by_field` — агрегации (sentiment/topic/product/urgency).

### Тулзы (CLI-скрипты)

**`python -m app.tools.build_kb`** — генерирует:
- `knowledge_base/knowledge_base.csv`
- `knowledge_base/knowledge_base.pdf`
- и добавляет переносы текста каждые ~100 символов для читабельности.

**`python -m app.tools.ingest_kb`** — грузит `knowledge_base.csv` в ChromaDB (если установлен `chromadb`).

**`python -m app.tools.ingest_pdf`** — загружает большие PDF в ChromaDB с чанкированием:
- Извлекает текст из PDF
- Разбивает на чанки (по умолчанию 1000 символов, перекрытие 100)
- Индексирует в ChromaDB

```bash
# Один файл
python -m app.tools.ingest_pdf ./knowledge_base/manual.pdf

# Все PDF в папке
python -m app.tools.ingest_pdf ./knowledge_base/ --all
```

**`app/tools/pdf_parser.py`** — модуль парсинга PDF и чанкирования:
- `load_pdf()` — извлечение текста из PDF
- `chunk_text()` — разбиение на чанки
- `load_and_chunk_pdf()` — полный цикл

---

## 📡 Команды и использование

| Команда | Описание |
|---------|----------|
| `/start` | Запуск бота и приветствие |
| `/help` | Справка по использованию |
| `/reply <текст>` | Классифицировать отзыв и предложить ответ |
| `/save <текст>` | Сохранить отзыв без генерации ответа |
| `/analytics` | Сводка по последним 50 отзывам |
| `/export_csv` | Экспорт всех отзывов в CSV-файл |

### Использование

1. Найдите бота в Telegram по ссылке
2. Отправьте `/start`
3. Отправьте отзыв клиента — бот классифицирует и предложит ответ!
4. Используйте `/analytics` для получения сводки

---

## ⚙️ Опциональные зависимости

В `requirements.txt` закомментированы:

```txt
# chromadb==0.6.3           # Векторный RAG (требует C++ Build Tools)
# langchain>=0.1.0          # Чанкирование больших PDF
# langchain-community>=0.0.10
# PyPDF2>=3.0.0
# tiktoken>=0.5.0
```

Раскомментируйте нужные строки перед установкой.

---

## 🧪 Тестирование проекта

### 1) Базовый запуск (CSV RAG)

```bash
# .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m app.tools.build_kb
.\.venv\Scripts\python -m app.bot

# vendor
pip install -r requirements.txt -t .\vendor
set PYTHONPATH=vendor
python -m app.tools.build_kb
python -m app.bot
```

Отправьте боту: `/reply Отличный сервис!`

### 2) Полный RAG (ChromaDB)

Раскомментируйте `chromadb` в `requirements.txt` перед установкой.

```bash
# .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m app.tools.ingest_kb
.\.venv\Scripts\python -m app.bot

# vendor
pip install -r requirements.txt -t .\vendor
set PYTHONPATH=vendor
python -m app.tools.ingest_kb
python -m app.bot
```

### 3) Большие PDF (100+ страниц)

Раскомментируйте `langchain`, `PyPDF2`, `tiktoken` в `requirements.txt` перед установкой.

```bash
# .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m app.tools.ingest_pdf ./knowledge_base/manual.pdf
.\.venv\Scripts\python -m app.bot

# vendor
pip install -r requirements.txt -t .\vendor
set PYTHONPATH=vendor
python -m app.tools.ingest_pdf ./knowledge_base/manual.pdf
python -m app.bot
```

### 4) Проверка команд

```bash
/reply Доставка опоздала на 3 дня!
/analytics
/export_csv
```

### 5) Тестовые отзывы

Используйте данные из `docs/test_dataset_20.md` для проверки классификации и генерации ответов.

---

## 📖 Документация и материалы

### Файлы документации
- `docs/system_prompt.md` — системный промпт и сценарии
- `docs/update_instructions.md` — как обновлять знания/промпт/модели
- `docs/test_dataset_20.md` — 20 вымышленных отзывов для тестов
- `docs/analytics_report_example.md` — пример структуры аналитического отчёта

### База знаний
- `knowledge_base/knowledge_base.csv` — база знаний (CSV)
- `knowledge_base/knowledge_base.pdf` — база знаний (PDF)

---

## 📄 Лицензия

MIT License — подробности в файле [LICENSE](LICENSE)

---

## 🎯 Заключение

**AI Assistant for Customer Feedback** — это готовый к использованию MVP для автоматизации обработки отзывов клиентов. Проект демонстрирует лучшие практики построения RAG-систем с использованием векторных баз данных, гибкой конфигурацией и надёжным fallback-механизмом.

### ✅ Преимущества проекта

- **Модульная архитектура** — чёткое разделение компонентов упрощает поддержку
- **RAG-подход** — ответы основаны на базе знаний компании
- **Fallback-система** — автоматический переход на CSV при недоступности ChromaDB
- **Аналитика** — встроенные сводки и экспорт в CSV
- **Гибкая настройка** — всё настраивается через .env

### 💡 Применение

Идеально подходит для:

- Обработки отзывов клиентов
- Автоматизации ответов на жалобы и благодарности
- Анализа тональности и тем
- Подготовки отчётов для маркетинга и поддержки

---

## 📞 Контакты

**Автор:** Ivan P  
**Telegram:** [@nonoyessure](https://t.me/nonoyessure)  

---

<div align="center">

**⭐ Ставьте звезду, если проект полезен!**

🚀

</div>
