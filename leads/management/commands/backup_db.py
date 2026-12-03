from datetime import datetime
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request
import uuid
from django.conf import settings
from django.core.management.base import BaseCommand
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
            os.getenv("ADMIN_ID")
            or os.getenv("TELEGRAM_CHAT_ID")
            or getattr(leads_views, "ADMIN_ID", None)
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

        boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
        fields = {
            "chat_id": str(chat_id),
            "caption": caption,
            "parse_mode": "HTML",
        }

        body_parts = []
        for name, value in fields.items():
            body_parts.append(
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n".encode("utf-8")
            )

        file_header = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="document"; filename="{backup_filename}"\r\n'
            f"Content-Type: application/x-sqlite3\r\n\r\n"
        ).encode("utf-8")

        with open(db_path, "rb") as db_file:
            file_bytes = db_file.read()

        body = b"".join(body_parts) + file_header + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
        url = f"https://api.telegram.org/bot{bot_token}/sendDocument"

        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            req = urllib.request.Request(
                url,
                data=body,
                headers={
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                    "Connection": "close",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    result = json.loads(resp.read().decode("utf-8"))
                    if result.get("ok"):
                        self.stdout.write(
                            self.style.SUCCESS(f"Бекап {backup_filename} успішно надіслано в Telegram!")
                        )
                        return
                    self.stderr.write(self.style.ERROR(f"Відповідь Telegram API: {result}"))
                    return
            except urllib.error.HTTPError as e:
                self.stderr.write(
                    self.style.ERROR(f"HTTP помилка {e.code}: {e.read().decode('utf-8', errors='ignore')}")
                )
                return
            except Exception as e:
                if attempt < max_attempts:
                    self.stdout.write(f"Спроба {attempt}/{max_attempts} не вдалася ({e}). Повтор через 4 с...")
                    time.sleep(4)
                else:
                    self.stderr.write(self.style.ERROR(f"Помилка відправки після {max_attempts} спроб: {e}"))
