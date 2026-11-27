from django.contrib import admin
from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("client_name", "phone", "product", "area_ha", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("client_name", "phone", "product")
    list_editable = ("status",)