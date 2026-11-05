from django.urls import path
from .views import measurement_entry_view, measurement_types_list

app_name = 'measurements'

urlpatterns = [
    path('', measurement_types_list, name='list'),
    path('visit/<uuid:visit_id>/entry/', measurement_entry_view, name='entry'),
]

