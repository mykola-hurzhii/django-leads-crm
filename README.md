# 🌾 Django Leads CRM — Бекенд та екосистема B2B-продажів «АгроПостач Плюс»

Центральна система керування каталогом, динамічним ціноутворенням та клієнтськими заявками (Single Source of Truth), що об'єднує [B2B-лендінг](https://github.com/mykola-hurzhii/agro-landing) та [AI-консультанта в Telegram](https://github.com/mykola-hurzhii/agro-ai-telegram-bot) у єдиний автоматизований контур.

- 🗄 **Адмін-панель CRM:** https://mykolahurzhii.pythonanywhere.com/admin/
- 🌐 **B2B-сайт із калькулятором:** https://mykola-hurzhii.github.io/agro-landing/
- 🤖 **AI-консультант у Telegram:** [@ai_biz_consult_2026_bot](https://t.me/ai_biz_consult_2026_bot)

---

## 🏗 Архітектура взаємодії

```text
┌─────────────────────────┐      GET /api/products/ (Ціни)       ┌──────────────────────────┐
│   B2B Landing Page      │ ◄──────────────────────────────────── │    Django CRM & API      │
│ (Калькулятор + Кошик)   │ ────────────────────────────────────► │ (PythonAnywhere / SQLite)│
└─────────────────────────┘      POST /api/new-lead/ (Заявки)     └────────────▲─────────────┘
                                                                               │
┌─────────────────────────┐      REST API (Прайс + Ліди + Sync)                │
│  AI Telegram Consultant │ ◄──────────────────────────────────────────────────┘
│ (Render + Gemini API +  │
│  fpdf2 + Web Scraper)   │ ──► Генерує PDF-пропозицію в пам'яті (io.BytesIO)
└─────────────────────────┘
