from django.urls import path
from .views import reports_center_view, export_excel_view, export_csv_view

app_name = 'reports'

urlpatterns = [
    path('', reports_center_view, name='center'),
    path('export/excel/', export_excel_view, name='export_excel'),
    path('export/csv/', export_csv_view, name='export_csv'),
]

