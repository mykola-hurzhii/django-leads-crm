from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Lead, Product
from .serializers import LeadSerializer, ProductSerializer

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
ADMIN_ID = os.environ.get("ADMIN_ID")


def send_telegram_alert(client_name, phone, product, area_ha):
    if not TELEGRAM_TOKEN or not ADMIN_ID:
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
    """Прийом заявок із Telegram-бота (по X-API-Key) та з офіційного B2B-сайту."""
    api_key = request.headers.get("X-API-Key")
    origin = request.headers.get("Origin", "")

    is_valid_key = api_key == settings.CRM_API_KEY
    is_landing_origin = origin == "https://mykola-hurzhii.github.io"

    if not (is_valid_key or is_landing_origin):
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


@api_view(['GET'])
def backup_db_api(request):
    """Віддає файл бази даних SQLite для зовнішнього воркера (захищено X-API-Key)."""
    api_key = request.headers.get("X-API-Key")
    if api_key != settings.CRM_API_KEY:
        return Response(
            {"error": "Invalid or missing API Key"},
            status=status.HTTP_403_FORBIDDEN,
        )

    db_path = Path(settings.DATABASES["default"]["NAME"])
    if not db_path.exists():
        return Response({"error": "Database file not found"}, status=status.HTTP_404_NOT_FOUND)

    response = FileResponse(open(db_path, "rb"), content_type="application/x-sqlite3")
    response["Content-Disposition"] = 'attachment; filename="db.sqlite3"'
    response["X-Leads-Count"] = str(Lead.objects.count())
    response["X-Products-Count"] = str(Product.objects.count())
    return response


@api_view(['GET'])
def export_bas_xml(request):
    """Формує XML-вивантаження заявок у стандарті CommerceML 2.05 для обміну з BAS."""
    api_key = request.headers.get("X-API-Key")
    if api_key != settings.CRM_API_KEY:
        return Response(
            {"error": "Invalid or missing API Key"},
            status=status.HTTP_403_FORBIDDEN,
        )

    root = ET.Element(
        "КоммерческаяИнформация",
        {
            "ВерсияСхемы": "2.05",
            "ДатаФормирования": timezone.now().strftime("%Y-%m-%dT%H:%M:%S"),
        },
    )

    for lead in Lead.objects.all().order_by("-created_at")[:50]:
        doc = ET.SubElement(root, "Документ")
        ET.SubElement(doc, "Ид").text = f"AGRO-LEAD-{lead.id}"
        ET.SubElement(doc, "Номер").text = str(lead.id)
        ET.SubElement(doc, "Дата").text = lead.created_at.strftime("%Y-%m-%d")
        ET.SubElement(doc, "ХозОперация").text = "Заказ товара"
        ET.SubElement(doc, "Роль").text = "Продавец"
        ET.SubElement(doc, "Валюта").text = "UAH"
        ET.SubElement(doc, "Комментарий").text = f"Площа: {lead.area_ha} га | Запит: {lead.product}"

        contragents = ET.SubElement(doc, "Контрагенты")
        ca = ET.SubElement(contragents, "Контрагент")
        ET.SubElement(ca, "Ид").text = f"CLIENT-{lead.id}"
        ET.SubElement(ca, "Наименование").text = lead.client_name
        contacts = ET.SubElement(ca, "Контакты")
        contact = ET.SubElement(contacts, "Контакт")
        ET.SubElement(contact, "Тип").text = "Телефон"
        ET.SubElement(contact, "Значение").text = lead.phone

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return HttpResponse(xml_bytes, content_type="application/xml; charset=utf-8")
