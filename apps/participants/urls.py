from django.urls import path
from .views import (
    ParticipantListView,
    ParticipantDetailView,
    ParticipantCreateView,
    ParticipantUpdateView,
    StudyVisitCreateView,
    AdditionalDataListView
)

app_name = 'participants'

urlpatterns = [
    path('', ParticipantListView.as_view(), name='list'),
    path('create/', ParticipantCreateView.as_view(), name='create'),
    path('additional-data/', AdditionalDataListView.as_view(), name='additional_data'),
    path('<uuid:pk>/', ParticipantDetailView.as_view(), name='detail'),
    path('<uuid:pk>/edit/', ParticipantUpdateView.as_view(), name='edit'),
    path('<uuid:participant_id>/visits/create/', StudyVisitCreateView.as_view(), name='visit_create'),
]

