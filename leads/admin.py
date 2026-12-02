from django.contrib import admin, messages
from .models import Lead, Product
from .parser import update_product_price


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('client_name', 'phone', 'product', 'area_ha', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    list_editable = ('status',)
    search_fields = ('client_name', 'phone', 'product')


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
