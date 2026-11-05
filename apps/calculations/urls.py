from django.urls import path
from .views import calculations_overview_view, recalculate_visit_view

app_name = 'calculations'

urlpatterns = [
    path('', calculations_overview_view, name='overview'),
    path('recalculate/<uuid:visit_id>/', recalculate_visit_view, name='recalculate_visit'),
]

