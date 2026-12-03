from datetime import datetime
import os
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
import requests
from leads.models import Lead, Product


class Command(BaseCommand):
    help = "Надсилає резервну копію бази даних SQLite у Telegram адміністратору"

    def handle(self, *args, **options):
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        chat_id = os.getenv("TELEGRAM_CHAT_ID")

        if not bot_token or not chat_id:
            self.stderr.write(
                self.style.ERROR("Помилка: не задані TELEGRAM_BOT_TOKEN або TELEGRAM_CHAT_ID.")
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
