import json
from datetime import date
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from apps.participants.models import Participant, StudyVisit
from apps.geography.models import Region, School
from apps.accounts.models import User, UserRole

@login_required
def dashboard_view(request):
    user = request.user

    # Scoped queries based on role
    participants_qs = Participant.objects.all()
    visits_qs = StudyVisit.objects.all()
    regions_qs = Region.objects.all()

    if user.is_regional_operator and user.assigned_region_id:
        participants_qs = participants_qs.filter(school__district__region_id=user.assigned_region_id)
        visits_qs = visits_qs.filter(participant__school__district__region_id=user.assigned_region_id)
        regions_qs = regions_qs.filter(id=user.assigned_region_id)

    total_participants = participants_qs.count()
    total_regions = regions_qs.count()
    total_visits = visits_qs.count()
    active_researchers = User.objects.filter(is_active=True).count()

    # Age & Sex distribution for Chart.js (7-9, 10-12, 13-15, 16-17)
    today = date.today()
    age_groups = {
        '7-9': {'M': 0, 'F': 0},
        '10-12': {'M': 0, 'F': 0},
        '13-15': {'M': 0, 'F': 0},
        '16-17': {'M': 0, 'F': 0},
        'Boshqa': {'M': 0, 'F': 0},
    }

    for p in participants_qs.values('birth_date', 'sex'):
        bdate = p['birth_date']
        sex = p['sex']
        if bdate:
            age = (today - bdate).days / 365.25
            if 7.0 <= age < 10.0:
                age_groups['7-9'][sex] += 1
            elif 10.0 <= age < 13.0:
                age_groups['10-12'][sex] += 1
            elif 13.0 <= age < 16.0:
                age_groups['13-15'][sex] += 1
            elif 16.0 <= age <= 18.0:
                age_groups['16-17'][sex] += 1
            else:
                age_groups['Boshqa'][sex] += 1

    chart_labels = ['7–9 yosh', '10–12 yosh', '13–15 yosh', '16–17 yosh']
    chart_boys = [age_groups['7-9']['M'], age_groups['10-12']['M'], age_groups['13-15']['M'], age_groups['16-17']['M']]
    chart_girls = [age_groups['7-9']['F'], age_groups['10-12']['F'], age_groups['13-15']['F'], age_groups['16-17']['F']]

    return render(request, 'core/dashboard.html', {
        'total_participants': total_participants,
        'total_regions': total_regions,
        'total_visits': total_visits,
        'active_researchers': active_researchers,
        'chart_labels_json': json.dumps(chart_labels),
        'chart_boys_json': json.dumps(chart_boys),
        'chart_girls_json': json.dumps(chart_girls),
    })

