from django.contrib import admin
from django.urls import path
from leads.views import new_lead_api, products_list_api, sync_parsed_prices

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/products/', products_list_api, name='products_list_api'),
    path('api/new-lead/', new_lead_api, name='new_lead_api'),
    path('api/sync-prices/', sync_parsed_prices, name='sync_parsed_prices'),
]
