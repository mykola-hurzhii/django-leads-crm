from decimal import Decimal, InvalidOperation
import html
import json
import os
from pathlib import Path
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Lead, Product
from .serializers import LeadSerializer, ProductSerializer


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
    payload = json.dumps({
        "chat_id": str(admin_id).strip(),
        "text": text,
        "parse_mode": "HTML",
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        urllib.request.urlopen(req, timeout=10)
    except urllib.error.HTTPError as e:
        print(f"[Telegram HTTP error {e.code}]: {e.read().decode('utf-8', errors='ignore')}")
    except Exception as e:
        print(f"[Telegram alert error]: {e}")
