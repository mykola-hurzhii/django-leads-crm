from django.contrib import admin
from django.urls import path
from leads.views import new_lead_api

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/new-lead/', new_lead_api, name='new_lead_api'),
]
