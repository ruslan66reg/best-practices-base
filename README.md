# База стандартов и лучших практик

Модуль «База стандартов и лучших практик» для ООО «Плазма Динамика»: каталог проверенных решений предприятия с модерацией, правами доступа и выгрузкой в презентацию.
Проект УрФУ 1795/ЛКП-9535-2026 (2). Куратор — Хрушков А. Е.

**Что умеет:**
- каталог с поиском и фильтрами;
- открытая часть для всех и закрытая для подтверждённых партнёров;
- автор вводит только «было» и «стало», а процент, множитель и цвет считает сервер;
- модерация с автопроверкой цифр;
- выгрузка карточки и квартального портфеля в PPTX.

## Состав
| Папка | Что внутри |
|---|---|
| `backend/` | Django 5 + DRF: API, роли, модерация, расчёт показателей, экспорт PPTX, тесты |
| `frontend/app/` | рабочий фронтенд: React + Vite поверх реального API — каталог, карточка, редактор с живым расчётом, модерация, вход |
| `frontend/prototype/` | кликабельный прототип всех экранов (HTML/JS, без сервера) — использовался для проверки сценариев |
| `docs/` | бэклог, архитектура, модель данных, API, матрица прав |
| `scripts/create_issues.py` | создаёт задачи и метки на GitHub из `docs/Бэклог.csv` |

## Запуск
**Docker (рекомендуется):**
```
docker compose up --build
```
- API: http://localhost:8000/api/v1/
- админка: http://localhost:8000/admin/
- прототип: http://localhost:8080/

Демо-пользователи создаёт `seed_demo`: `admin@demo.local`, `author@demo.local`, `partner@demo.local`. Пароль `demo-pass-2026`, только для локальной разработки.

**Без Docker (SQLite):**
```
cd backend
python -m venv .venv && .venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations accounts practices
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
python manage.py test        # 17 тестов: 11 на логику расчёта и 6 сквозных по API
```
После первого `makemigrations` закоммитьте папки `migrations/`.

**Фронтенд (React + Vite):**
```
cd frontend/app
npm install
npm run dev        # http://localhost:5173, запросы /api проксируются на Django
```
Бэкенд должен быть запущен на `http://127.0.0.1:8000`. Подробности — в `frontend/app/README.md`.

## Проверено запуском
Состояние на 26.11.2026: миграции применяются, `manage.py test` — 17 из 17 проходят,
сервер поднимается, разграничение прав проверено по всем четырём ролям через HTTP,
расчёт показателей и выгрузка портфеля в PPTX работают, сквозной сценарий
«автор заполняет → система подсвечивает ошибку → модератор публикует → карточка в каталоге»
пройден в браузере. Скриншоты — в `docs/screenshots/`.

## Основные эндпоинты (`/api/v1`)
| Метод | Путь | Кто |
|---|---|---|
| POST | `auth/token` (`username` = почта, `password`) | все |
| GET | `auth/me` | вошедшие |
| POST | `partners/register` | гость |
| GET, POST | `partners/requests/`, `…/{id}/approve`, `…/{id}/reject` | админ |
| GET | `practices/?q=&industry=&tool=&year=` | все (только опубликованные) |
| GET | `practices/?mine=1` · `practices/?status=review` | автор · админ |
| GET | `practices/{id}/` (для гостя без закрытых полей, `locked: true`) | все |
| POST, PATCH, DELETE | `practices/` · `practices/{id}/` | автор (свои черновики), админ |
| POST | `practices/{id}/submit` · `approve` · `return` (`comment`) · `unpublish` | автор · админ |
| GET | `practices/moderation-queue/` (с автопроверкой) | админ |
| POST | `practices/{id}/image` · `practices/{id}/attachments` (multipart) | автор, админ |
| GET | `attachments/{id}/download` | партнёр+ |
| GET | `practices/{id}/slide/` → .pptx | партнёр+ |
| POST | `portfolio/export` (`ids` или `industry`, `year`) → .pptx | автор, админ |
| POST | `metrics/calc` (`before`, `after`, `direction`) | все |

## Использование ИИ
Отчёт об использовании вспомогательных инструментов — в материалах контрольной точки.
