from django.urls import path
from .views import (
    reports_center_view,
    export_excel_view,
    export_csv_view,
    export_participant_pdf_view
)

app_name = 'reports'

urlpatterns = [
    path('', reports_center_view, name='center'),
    path('export/excel/', export_excel_view, name='export_excel'),
    path('export/csv/', export_csv_view, name='export_csv'),
    path('export/pdf/participant/<uuid:participant_id>/', export_participant_pdf_view, name='export_participant_pdf'),
]

