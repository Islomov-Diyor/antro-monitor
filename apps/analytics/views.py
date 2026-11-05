from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from apps.participants.models import Participant, StudyVisit
from apps.calculations.models import CalculatedResult
from apps.geography.models import Region

@login_required
def cross_sectional_view(request):
    regions = Region.objects.all()
    return render(request, 'analytics/cross_sectional.html', {
        'regions': regions,
    })

@login_required
def longitudinal_view(request):
    participants = Participant.objects.filter(visits__visit_number__gte=2).distinct()
    return render(request, 'analytics/longitudinal.html', {
        'participants': participants,
    })
