# 🌾 Django Leads CRM — Система обліку B2B-заявок «АгроПостач Плюс»

Вебпанель адміністратора та REST API бекенд для централізованого збору й обробки заявок клієнтів із [B2B-лендінгу](https://github.com/mykola-hurzhii/agro-landing) та [AI-консультанта в Telegram](https://github.com/mykola-hurzhii/agro-ai-telegram-bot).

- 🗄 **Адмін-панель CRM:** https://mykolahurzhii.pythonanywhere.com/admin/
- 🌐 **B2B-сайт із калькулятором:** https://mykola-hurzhii.github.io/agro-landing/
- 🤖 **AI-консультант у Telegram:** [@ai_biz_consult_2026_bot](https://t.me/ai_biz_consult_2026_bot)

## Основний функціонал

- **REST API приймання лідів (`/api/new-lead/`):** приймає JSON-заявки із сайту та Telegram-бота, автоматично створює записи в базі даних і підтримує політики CORS / Private Network Access.
- **Миттєві сповіщення менеджера:** автоматична відправка детальної картки заявки в Telegram при надходженні нового замовлення із сайту (без зберігання API-токенів на фронтенді).
- **Адмін-панель для менеджерів:** облік контактів, товарів, площі господарств (га), пошук за клієнтами й номерами телефонів, фільтрація та швидка зміна статусів (`Нова заявка`, `В роботі`, `Виконано`).

## Стек технологій

- **Python 3, Django 6.1.3**
- **SQLite3**
- **REST API** (JSON, `urllib`)
- **PythonAnywhere** (хостинг)
