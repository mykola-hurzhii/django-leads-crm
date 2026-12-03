from django.contrib import admin
from django.urls import path
from leads import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/products/', views.products_list_api, name='products_list_api'),
    path('api/new-lead/', views.new_lead_api, name='new_lead_api'),
    path('api/sync-prices/', views.sync_parsed_prices, name='sync_parsed_prices'),
    path('api/backup-db/', views.backup_db_api, name='backup_db_api'),
    path('api/export/bas-xml/', views.export_bas_xml, name='export_bas_xml'),
]
