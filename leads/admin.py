from datetime import datetime
import io
from django.contrib import admin, messages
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

        # Стилізація шапки таблиці (фірмовий темно-зелений колір АгроПостач Плюс)
        header_fill = PatternFill(start_color="1B4332", end_color="1B4332", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 24

        # Заповнення рядків даними з бази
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

        # Автоматичний підбір ширини колонок під вміст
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
        for product in queryset:
            ok, msg = update_product_price(product)
            if ok:
                updated_count += 1
            else:
                errors.append(msg)

        if updated_count:
            self.message_user(
                request,
                f"Успішно оновлено цін з інтернету: {updated_count}.",
                level=messages.SUCCESS,
            )
        for err in errors:
            self.message_user(request, err, level=messages.WARNING)
