from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    path('mark/', views.mark_attendance, name='mark'),
    path('api/recognize/', views.api_recognize, name='api_recognize'),
    path('records/', views.records, name='records'),
    path('records/export/', views.export_csv, name='export_csv'),
]
