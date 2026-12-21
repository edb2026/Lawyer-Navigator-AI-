# Lawyer Navigator AI

AI-платформа для поиска, проверки и сравнения адвокатов в США. MVP — штат **Washington**.

<p align="center"><img src="docs/design-mobile.png" width="320" alt="Lawyer Navigator AI — design"></p>

> ⚠️ Все адвокаты в репозитории **вымышленные** (помечены DEMO). Сервис не даёт юридических консультаций.

🖥 **Демо без сервера:** `demo/` — открывается в браузере, работает на вымышленных данных. Языки: English (основной), Español, Русский.

🌍 **14 языков интерфейса:** English, Español, Русский (`demo/i18n.js`) и 中文, العربية (справа налево), हिन्दी, Polski, Tagalog, Tiếng Việt, 한국어, Kreyòl ayisyen, Українська, Português, বাংলা (`demo/i18n-more.js`, машинный перевод, на сайте помечен как автоматический).

🌐 **Добавить язык:** скопируйте блок `en` в `demo/i18n.js`, переведите значения и добавьте язык в `LANG_LIST`. Ключевые слова для распознавания проблем на новом языке — в `EXTRA_KEYWORDS` там же.

🗽 **Реальные данные:** Нью-Йорк — официальные открытые данные, импорт: `python -m app.sources.ny_open_data --in-state --out data/ny.json`. Флорида — запрос в коллегию адвокатов ([готовое письмо](docs/requests/florida_bar_request.md)), импорт: `python -m app.sources.fl_bar --file FloridaBar.xlsx --out data/fl.json`. Запуск: `LN_DATA_FILE=data/ny.json,data/fl.json uvicorn app.main:app`. Реальные записи в репозиторий не коммитятся.

🗺 **[Расширение на 16 штатов: города и доступ к данным → docs/STATES.md](docs/STATES.md)**

📄 **«Разобраться с письмом»:** фото письма → что это за документ, срок ответа, кнопка «Найти адвоката». Личные номера можно закрасить прямо на фото; страница фото не сохраняет и стирает его сразу после разбора. Чтение фото работает внутри приложения Claude (Claude читает закрашенный вариант); на GitHub Pages показывается пример.

🧭 **В демо уже 16 штатов:** Нью-Йорк — живые официальные данные, Вашингтон — демо, остальные 14 штатов — крупные города и ссылка на официальный реестр адвокатов (`demo/states.js`, страница `#states`).

📄 **[Выводы и риски по ТЗ → docs/REVIEW.md](docs/REVIEW.md)** · [Источники данных](docs/DATA_SOURCES.md) · [Схема БД](db/schema.sql)

## Что умеет MVP
| ТЗ | Где |
|---|---|
| AI-диалог, уточняющие вопросы, экстренные ситуации (3.2) | `backend/app/core/triage.py` |
| Определение специализации (3.3) | `backend/app/core/specializations.py`, `llm.py` |
| Поиск и фильтры (4), AI Matching с объяснением (9) | `backend/app/core/matching.py` |
| Раздельные показатели и методология (7) | `backend/app/core/scoring.py` |
| Аналитический отчёт из 9 разделов с источниками (6) | `backend/app/core/reports.py` |
| Сравнение адвокатов (8) | `POST /api/compare`, `frontend/app/compare` |
| Профиль, «сообщить об ошибке» (10, 18) | `frontend/app/attorneys/[id]` |
| Источники и политики доступа (13) | `backend/app/sources/connectors.py` |
| Админ: ошибки, свежесть данных (12) | `/api/admin/*` (⚠ без auth) |

## Запуск

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                      # тесты
uvicorn app.main:app --reload  # http://localhost:8000/docs

# Frontend (в другом терминале)
cd frontend
npm install
npm run dev                    # http://localhost:3000
```

Или всё сразу: `docker compose up`.

AI-часть работает и без ключа (правила). С `OPENAI_API_KEY` модель используется для классификации проблемы и формулировки обзора. При этом ответ модели проверяется по закрытому списку категорий, а новые факты она добавлять не может.

## Архитектура
```
frontend (Next.js, TS) ──/api──▶ backend (FastAPI)
                                   ├─ core/triage      диалог + экстренный экран
                                   ├─ core/matching    поиск, подбор, причины
                                   ├─ core/scoring     4 раздельных показателя
                                   ├─ core/reports     отчёт, каждый факт → источник
                                   ├─ sources/*        коннекторы (выключены до подтверждения прав)
                                   └─ data/repository  in-memory → PostgreSQL (db/schema.sql)
```

## Принципы, закреплённые в коде и тестах
* Платное продвижение не участвует в ранжировании (`test_sponsored_does_not_change_order`).
* Жалоба ≠ нарушение (`test_complaint_is_never_counted_as_violation`).
* Нет отзывов → «нет данных», а не 0 (`test_no_reviews_returns_none_not_zero`).
* Утверждения в отчёте без источника уходят в «Information Gaps».

- **Immigration news:** `/<lang>/immigration-news/` in 14 languages, updated every 3 hours from official sources (USCIS, Federal Register). Paid machine translation is prepared and off. See docs/NEWS.md.
