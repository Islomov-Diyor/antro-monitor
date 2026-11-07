import json
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import WhoReferenceLms, NationalReferenceCurve, ResearchProtocol, IndicatorChoices
from .services import NationalReferenceService
from apps.geography.models import Region
from apps.measurements.models import Instrument, MeasurementType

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
    indicator = request.GET.get('indicator', IndicatorChoices.HEIGHT_FOR_AGE)
    sex = request.GET.get('sex', 'M')
    region_id = request.GET.get('region', '')
    
    protocols = ResearchProtocol.objects.all()
    regions = Region.objects.all()
    national_curves = NationalReferenceCurve.objects.filter(
        indicator=indicator, sex=sex
    ).order_by('age_months')[:50]

    # Sample sufficiency evaluation
    sample_eval = NationalReferenceService.evaluate_sample_readiness(
        indicator=indicator,
        sex=sex,
        region_id=int(region_id) if region_id else None
    )

    # Dual curve comparison data (WHO vs National)
    dual_data = NationalReferenceService.get_dual_curve_comparison(indicator, sex)

    return render(request, 'references/national_scaffold.html', {
        'protocols': protocols,
        'regions': regions,
        'selected_region': region_id,
        'selected_indicator': indicator,
        'selected_sex': sex,
        'indicators': IndicatorChoices.choices,
        'national_curves': national_curves,
        'has_curves': national_curves.exists(),
        'sample_eval': sample_eval,
        'dual_data_json': json.dumps(dual_data),
    })


@login_required
def protocols_view(request):
    """
    Module 8: Tekshirish usullari – Measurement protocols, instruments, calibration, QC.
    SOPs, instrument calibration tracking, tolerance limits, and replicate rules.
    """
    protocols = ResearchProtocol.objects.all().order_by('-approval_date')
    instruments = Instrument.objects.all().order_by('name')
    measurement_types = MeasurementType.objects.filter(is_active=True).order_by('display_order')

    return render(request, 'references/protocols.html', {
        'protocols': protocols,
        'instruments': instruments,
        'measurement_types': measurement_types,
    })

