from datetime import datetime
import os
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
import requests
from leads import views as leads_views
from leads.models import Lead, Product


class Command(BaseCommand):
    help = "Надсилає резервну копію бази даних SQLite у Telegram адміністратору"

    def handle(self, *args, **options):
        bot_token = (
            os.getenv("TELEGRAM_TOKEN")
            or os.getenv("TELEGRAM_BOT_TOKEN")
            or getattr(leads_views, "TELEGRAM_TOKEN", None)
        )
        chat_id = (
            os.getenv("TELEGRAM_CHAT_ID")
            or os.getenv("CHAT_ID")
            or getattr(leads_views, "TELEGRAM_CHAT_ID", None)
            or getattr(leads_views, "CHAT_ID", None)
            or getattr(leads_views, "ADMIN_CHAT_ID", None)
        )

        if not bot_token or not chat_id:
            self.stderr.write(
                self.style.ERROR(
                    f"Не знайдено параметри (token={'OK' if bot_token else 'MISSING'}, chat_id={'OK' if chat_id else 'MISSING'})."
                )
            )
            return

        db_path = Path(settings.DATABASES["default"]["NAME"])
        if not db_path.exists():
            self.stderr.write(self.style.ERROR(f"Файл БД не знайдено: {db_path}"))
            return

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        backup_filename = f"agro_crm_backup_{timestamp}.sqlite3"
        caption = (
            f"🗄 <b>Резервна копія БД AgroPostach CRM</b>\n"
            f"📅 Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
            f"📋 Заявок у базі: <b>{Lead.objects.count()}</b>\n"
            f"📦 Товарів у каталозі: <b>{Product.objects.count()}</b>"
        )

        url = f"https://api.telegram.org/bot{bot_token}/sendDocument"
        with open(db_path, "rb") as db_file:
            response = requests.post(
                url,
                data={"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"},
                files={"document": (backup_filename, db_file, "application/x-sqlite3")},
                timeout=30,
            )

        if response.status_code == 200 and response.json().get("ok"):
            self.stdout.write(self.style.SUCCESS(f"Бекап {backup_filename} успішно надіслано в Telegram!"))
        else:
            self.stderr.write(self.style.ERROR(f"Помилка Telegram API: {response.text}"))
