from decimal import Decimal, InvalidOperation
import json
import os
import urllib.request
from django.conf import settings
from django.utils import timezone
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


@api_view(['GET', 'POST'])
def sync_parsed_prices(request):
    """Захищений міст для зовнішнього воркера (Render): віддає URL та приймає спарсені ціни."""
    api_key = request.headers.get("X-API-Key")
    if api_key != settings.CRM_API_KEY:
        return Response(
            {"error": "Invalid or missing API Key"},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == 'GET':
        items = Product.objects.exclude(source_url__isnull=True).exclude(source_url='')
        data = [
            {
                "id": p.id,
                "name": p.name,
                "source_url": p.source_url,
                "css_selector": p.css_selector,
            }
            for p in items
        ]
        return Response(data, status=status.HTTP_200_OK)

    updated = 0
    for row in request.data:
        try:
            product = Product.objects.get(id=row["id"])
            product.parsed_price = Decimal(str(row["parsed_price"]))
            product.last_parsed_at = timezone.now()
            product.save(update_fields=["parsed_price", "last_parsed_at"])
            updated += 1
        except (Product.DoesNotExist, KeyError, InvalidOperation, TypeError):
            continue

    return Response({"status": "ok", "updated": updated}, status=status.HTTP_200_OK)
