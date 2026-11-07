from django.urls import path
from .views import who_reference_list_view, national_reference_scaffold_view, protocols_view

app_name = 'references'

urlpatterns = [
    path('', who_reference_list_view, name='who_list'),
    path('national/', national_reference_scaffold_view, name='national_scaffold'),
    path('protocols/', protocols_view, name='protocols'),
]

