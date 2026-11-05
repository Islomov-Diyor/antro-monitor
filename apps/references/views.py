from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import WhoReferenceLms, NationalReferenceCurve, ResearchProtocol, IndicatorChoices

@login_required
def who_reference_list_view(request):
    indicator = request.GET.get('indicator', IndicatorChoices.HEIGHT_FOR_AGE)
    sex = request.GET.get('sex', 'M')

    references = WhoReferenceLms.objects.filter(
        indicator=indicator,
        sex=sex
    ).order_by('age_months')

    total_records = WhoReferenceLms.objects.count()

    return render(request, 'references/who_list.html', {
        'references': references,
        'total_records': total_records,
        'selected_indicator': indicator,
        'selected_sex': sex,
        'indicators': IndicatorChoices.choices,
    })

@login_required
def national_reference_scaffold_view(request):
    """
    Section 7: National reference module (scaffold only in this build)
    Data model + UI skeleton: choose indicator, sex, age range, region coverage,
    sample version, model (LMS / GAMLSS / quantile regression), percentile levels.
    Shows banner: 'Requires sufficient sample; preliminary reference'
    """
    protocols = ResearchProtocol.objects.all()
    national_curves = NationalReferenceCurve.objects.all().order_by('age_months')[:50]

    return render(request, 'references/national_scaffold.html', {
        'protocols': protocols,
        'national_curves': national_curves,
        'has_curves': national_curves.exists(),
    })

