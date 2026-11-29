import json
import os
import urllib.request
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Lead

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "9061682504:AAHdVk4bMwRX8sK46hrP35zJu9VhVuTfYy0")
ADMIN_ID = int(os.environ.get("ADMIN_ID", 5281798463))


def send_telegram_alert(client_name, phone, product, area_ha):
    if not TELEGRAM_TOKEN:
        return
    text = (
        f"🌐 *Нова заявка з B2B-сайту!*\n\n"
        f"👤 *Клієнт:* {client_name}\n"
        f"📞 *Телефон:* `{phone}`\n"
        f"🌾 *Запит:* {product}\n"
        f"📐 *Площа:* {area_ha} га"
    )
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": ADMIN_ID,
        "text": text,
        "parse_mode": "Markdown",
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print(f"[Telegram alert error]: {e}")


@csrf_exempt
def new_lead_api(request):
    response_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Private-Network": "true",
    }

    if request.method == "OPTIONS":
        return JsonResponse({"status": "ok"}, headers=response_headers)

    if request.method != "POST":
        return JsonResponse(
            {"error": "Method not allowed"}, status=405, headers=response_headers
        )

    try:
        data = json.loads(request.body.decode("utf-8"))
        client_name = data.get("client_name", "Клієнт із сайту")
        phone = data.get("phone", "Не вказано")
        product = data.get("product") or data.get("comment") or "Заявка з калькулятора"
        area_ha = int(data.get("area_ha") or data.get("area") or 0)

        Lead.objects.create(
            client_name=client_name,
            phone=phone,
            product=product,
            area_ha=area_ha,
        )

        # Якщо заявка прийшла із сайту (а не з Telegram-бота), дублюємо сповіщення в Telegram
        if not client_name.endswith("(TG)"):
            send_telegram_alert(client_name, phone, product, area_ha)

        return JsonResponse({"status": "ok"}, status=200, headers=response_headers)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400, headers=response_headers)
