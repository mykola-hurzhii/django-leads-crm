import json
import os
import urllib.request
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Lead

TELEGRAM_TOKEN = os.environ.get(
    "TELEGRAM_TOKEN", "9061682504:AAHdVk4bMwRX8sK46hrP35zJu9VhVuTfYy0"
)
ADMIN_ID = os.environ.get("ADMIN_ID", "5281798463")


def notify_telegram_admin(lead):
    """Надсилає сповіщення менеджеру в Telegram про нову заявку з сайту."""
    if not TELEGRAM_TOKEN or "ВСТАВ_СЮДИ" in TELEGRAM_TOKEN:
        return

    text = (
        f"🌐 <b>Нова заявка з сайту АгроПостач Плюс!</b>\n\n"
        f"👤 <b>Клієнт:</b> {lead.client_name}\n"
        f"📞 <b>Телефон:</b> {lead.phone}\n"
        f"📋 <b>Деталі:</b> {lead.product}\n"
        f"🌾 <b>Площа:</b> {lead.area_ha} га\n"
        f"🗄 <b>CRM ID:</b> #{lead.id}"
    )

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": ADMIN_ID,
        "text": text,
        "parse_mode": "HTML",
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=5)
    except Exception as e:
        print(f"[Помилка сповіщення в Telegram]: {e}")


@csrf_exempt
def create_lead_api(request):
    if request.method == "OPTIONS":
        response = JsonResponse({"status": "ok"})
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type"
        response["Access-Control-Allow-Private-Network"] = "true"
        return response

    if request.method == "POST":
        try:
            data = json.loads(request.body)
            client_name = data.get("client_name", "Без імені")[:100]

            lead = Lead.objects.create(
                client_name=client_name,
                phone=data.get("phone", "")[:30],
                product=data.get("product", "Запит із сайту")[:200],
                area_ha=int(data.get("area_ha", 0) or 0),
                status="new",
            )

            # Відправляємо в Telegram лише заявки із сайту (бо бот шле свої сам)
            if not client_name.endswith("(TG)"):
                notify_telegram_admin(lead)

            response = JsonResponse({"status": "success", "id": lead.id})
            response["Access-Control-Allow-Origin"] = "*"
            response["Access-Control-Allow-Private-Network"] = "true"
            return response

        except Exception as e:
            response = JsonResponse({"status": "error", "message": str(e)}, status=400)
            response["Access-Control-Allow-Origin"] = "*"
            response["Access-Control-Allow-Private-Network"] = "true"
            return response

    return JsonResponse({"status": "method not allowed"}, status=405)