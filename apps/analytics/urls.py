from django.urls import path
from .views import cross_sectional_view, longitudinal_view

app_name = 'analytics'

urlpatterns = [
    path('cross-sectional/', cross_sectional_view, name='cross_sectional'),
    path('longitudinal/', longitudinal_view, name='longitudinal'),
]

