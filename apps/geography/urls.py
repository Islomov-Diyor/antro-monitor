from django.urls import path
from .views import api_get_districts, api_get_schools, geography_overview

app_name = 'geography'

urlpatterns = [
    path('', geography_overview, name='overview'),
    path('api/districts/', api_get_districts, name='api_districts'),
    path('api/schools/', api_get_schools, name='api_schools'),
]

