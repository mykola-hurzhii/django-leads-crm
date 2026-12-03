from datetime import datetime
import io
from django.contrib import admin, messages
from django.db.models import Count, Sum
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from .models import Lead, Product
from .parser import update_product_price


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('client_name', 'phone', 'product', 'area_ha', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    list_editable = ('status',)
    search_fields = ('client_name', 'phone', 'product')
    actions = ['export_leads_to_excel']

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}

        totals = Lead.objects.aggregate(
            total_leads=Count('id'),
            total_area=Sum('area_ha'),
        )
        total_leads = totals['total_leads'] or 0
        total_area = totals['total_area'] or 0

        status_counts = {
            item['status']: item['count']
            for item in Lead.objects.values('status').annotate(count=Count('id'))
        }

        new_count = status_counts.get('new', 0)
        in_progress_count = status_counts.get('in_progress', 0)
        done_count = status_counts.get('done', 0)
        conversion_rate = round((done_count / total_leads) * 100, 1) if total_leads > 0 else 0

        extra_context['kpi'] = {
            'total_leads': total_leads,
            'total_area': round(total_area, 1),
            'new_count': new_count,
            'in_progress_count': in_progress_count,
            'done_count': done_count,
            'conversion_rate': conversion_rate,
        }

        return super().changelist_view(request, extra_context=extra_context)

    @admin.action(description="📥 Експортувати вибрані заявки в Excel (.xlsx)")
    def export_leads_to_excel(self, request, queryset):
        wb = Workbook()
        ws = wb.active
        ws.title = "Заявки клієнтів"

        headers = [
            "ID",
            "Ім'я клієнта",
            "Телефон",
            "Товар / Деталі запиту",
            "Площа (га)",
            "Статус",
            "Дата звернення",
        ]
        ws.append(headers)

        header_fill = PatternFill(start_color="1B4332", end_color="1B4332", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 24

        for lead in queryset:
            ws.append([
                lead.id,
                lead.client_name,
                lead.phone,
                lead.product,
                lead.area_ha,
                lead.get_status_display(),
                lead.created_at.strftime("%d.%m.%Y %H:%M"),
            ])

        for col in ws.columns:
            max_length = 0
            col_letter = col[0].column_letter
            for cell in col:
                val_len = len(str(cell.value or ""))
                if val_len > max_length:
                    max_length = val_len
            ws.column_dimensions[col_letter].width = min(max_length + 4, 60)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        filename = f"AgroPostach_Leads_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'unit',
        'price',
        'parsed_price',
        'price_adjustment',
        'display_active_price',
        'use_parsed_price',
        'in_stock',
    )
    list_filter = ('category', 'use_parsed_price', 'in_stock')
    list_editable = ('price', 'price_adjustment', 'use_parsed_price', 'in_stock')
    search_fields = ('name',)
    readonly_fields = ('parsed_price', 'display_active_price', 'last_parsed_at', 'updated_at')
    actions = ['parse_selected_prices']

    fieldsets = (
        ('Основна інформація', {
            'fields': ('name', 'category', 'unit', 'norm_per_ha', 'in_stock'),
        }),
        ('Керування ціною та автопарсинг', {
            'fields': (
                'price',
                'parsed_price',
                'price_adjustment',
                'display_active_price',
                'use_parsed_price',
                'source_url',
                'css_selector',
                'last_parsed_at',
            ),
        }),
    )

    @admin.display(description="Фінальна ціна (грн)")
    def display_active_price(self, obj):
        return f"{obj.active_price} грн"

    @admin.action(description="🔄 Оновити ціни з сайтів-донорів")
    def parse_selected_prices(self, request, queryset):
        updated_count = 0
        errors = []
        proxy_blocked = False

        for product in queryset:
            ok, msg = update_product_price(product)
            if ok:
                updated_count += 1
            elif "403 Forbidden" in msg or "Tunnel connection failed" in msg:
                proxy_blocked = True
                break
            else:
                errors.append(msg)

        if proxy_blocked:
            self.message_user(
                request,
                "ℹ️ Прямий парсинг із цього сервера обмежений проксі-політикою хостингу. "
                "Ціни автоматично оновлюються воркером на Render (кожні 6 год) або миттєво за командою /sync у Telegram-боті.",
                level=messages.INFO,
            )
            return

        if updated_count:
            self.message_user(
                request,
                f"Успішно оновлено цін з інтернету: {updated_count}.",
                level=messages.SUCCESS,
            )
        for err in errors:
            self.message_user(request, err, level=messages.WARNING)
