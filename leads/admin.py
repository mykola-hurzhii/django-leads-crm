from django.contrib import admin
from .models import Lead, Product


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('client_name', 'phone', 'product', 'area_ha', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    list_editable = ('status',)
    search_fields = ('client_name', 'phone', 'product')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'norm_per_ha', 'unit', 'price', 'in_stock', 'updated_at')
    list_filter = ('category', 'in_stock')
    list_editable = ('price', 'in_stock')
    search_fields = ('name',)