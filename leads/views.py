import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def send_telegram_alert(client_name, phone, product, area_ha):
    token = (
        getattr(settings, "TELEGRAM_TOKEN", None)
        or getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or os.environ.get("TELEGRAM_TOKEN")
        or os.environ.get("TELEGRAM_BOT_TOKEN")
    )
    admin_id = (
        getattr(settings, "ADMIN_ID", None)
        or getattr(settings, "ADMIN_CHAT_ID", None)
        or os.environ.get("ADMIN_ID")
        or os.environ.get("ADMIN_CHAT_ID")
    )

    if not token or not admin_id:
        print(f"[Telegram alert skipped]: token={bool(token)}, admin_id={bool(admin_id)}")
        return

    text = (
        f"🌐 <b>Нова заявка з B2B-сайту!</b>\n\n"
        f"👤 <b>Клієнт:</b> {html.escape(str(client_name))}\n"
        f"📞 <b>Телефон:</b> <code>{html.escape(str(phone))}</code>\n"
        f"🌾 <b>Запит:</b> {html.escape(str(product))}\n"
        f"📐 <b>Площа:</b> {html.escape(str(area_ha))} га"
    )
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": str(admin_id).strip(),
        "text": text,
        "parse_mode": "HTML",
    }

    session = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["POST"],
    )
    session.mount("https://", HTTPAdapter(max_retries=retries))

    try:
        resp = session.post(url, json=payload, timeout=10)
        if not resp.ok:
            print(f"[Telegram HTTP error {resp.status_code}]: {resp.text}")
    except Exception as e:
        print(f"[Telegram alert error]: {e}")
