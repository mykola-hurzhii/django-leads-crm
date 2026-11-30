import json
import os
import urllib.request
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Product
from .serializers import LeadSerializer, ProductSerializer

TELEGRAM_TOKEN = os.environ.get(
    "TELEGRAM_TOKEN", "9061682504:AAHdVk4bMwRX8sK46hrP35zJu9VhVuTfYy0"
)
ADMIN_ID = os.environ.get("ADMIN_ID", "5281798463")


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


@api_view(['GET'])
def products_list_api(request):
    """Повертає список товарів у наявності для сайту та Telegram-бота."""
    products = Product.objects.filter(in_stock=True)
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
def new_lead_api(request):
    """Захищений ендпоінт прийому заявок із сайту та Telegram-бота."""
    api_key = request.headers.get("X-API-Key")
    if api_key != settings.CRM_API_KEY:
        return Response(
            {"error": "Invalid or missing API Key"},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = LeadSerializer(data=request.data)
    if serializer.is_valid():
        lead = serializer.save()
        if not lead.client_name.endswith("(TG)"):
            send_telegram_alert(lead.client_name, lead.phone, lead.product, lead.area_ha)
        return Response(
            {"status": "ok", "lead": serializer.data},
            status=status.HTTP_201_CREATED,
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)