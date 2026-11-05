import csv
from datetime import datetime
from django.shortcuts import render
from django.http import HttpResponse, StreamingHttpResponse
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext_lazy as _
from .excel_exporter import generate_scientific_excel_export
from apps.participants.models import Participant, StudyVisit
from apps.geography.models import Region
from apps.audit.models import AuditLog, AuditAction

@login_required
def reports_center_view(request):
    regions = Region.objects.all()
    total_participants = Participant.objects.count()
    total_visits = StudyVisit.objects.count()

    return render(request, 'reports/export_center.html', {
        'regions': regions,
        'total_participants': total_participants,
        'total_visits': total_visits,
    })

@login_required
def export_excel_view(request):
    region_id = request.GET.get('region')
    excel_stream = generate_scientific_excel_export(request.user, region_id)

    # Log audit event
    AuditLog.objects.create(
        user=request.user,
        action=AuditAction.EXPORT,
        model_name='ScientificExcelExport',
        object_id='all',
        object_repr='Multi-sheet Scientific Excel Export',
        changes={'format': 'xlsx', 'region_id': region_id}
    )

    filename = f"ANTHRO_MONITOR_DATA_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response = HttpResponse(
        excel_stream.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response

@login_required
def export_csv_view(request):
    """
    Exports a clean CSV file specifically formatted for statistical packages (R, SPSS, Stata, Python).
    """
    filename = f"anthro_monitor_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('\ufeff') # UTF-8 BOM for Excel compatibility

    writer = csv.writer(response)
    writer.writerow([
        'study_code', 'sex', 'birth_date', 'region', 'district', 'school',
        'residence_type', 'visit_number', 'visit_date', 'age_months',
        'height_cm', 'weight_kg', 'bmi', 'hfa_zscore', 'hfa_percentile',
        'bfa_zscore', 'bfa_percentile', 'whtr'
    ])

    visits = StudyVisit.objects.select_related(
        'participant__school__district__region'
    ).prefetch_related('calculated_results').order_by('participant__study_code', 'visit_number')

    if request.user.is_regional_operator and request.user.assigned_region_id:
        visits = visits.filter(participant__school__district__region_id=request.user.assigned_region_id)

    for v in visits:
        p = v.participant
        school = p.school
        district = school.district
        region = district.region
        res_map = {r.indicator_code: r for r in v.calculated_results.all()}

        bmi_item = res_map.get('BMI')
        hfa_item = res_map.get('HEIGHT_FOR_AGE_Z')
        bfa_item = res_map.get('BMI_FOR_AGE_Z')
        whtr_item = res_map.get('WAIST_HEIGHT_RATIO')

        h_val = float(hfa_item.value) if hfa_item else ''
        w_val = ''
        weight_calc = res_map.get('WEIGHT')
        if weight_calc:
            w_val = float(weight_calc.value)

        writer.writerow([
            p.study_code,
            p.sex,
            p.birth_date.strftime('%Y-%m-%d'),
            region.code,
            district.name_uz,
            school.code,
            school.residence_type,
            v.visit_number,
            v.visit_date.strftime('%Y-%m-%d'),
            float(v.age_months_exact),
            h_val,
            w_val,
            float(bmi_item.value) if bmi_item else '',
            float(hfa_item.z_score) if (hfa_item and hfa_item.z_score is not None) else '',
            float(hfa_item.percentile) if (hfa_item and hfa_item.percentile is not None) else '',
            float(bfa_item.z_score) if (bfa_item and bfa_item.z_score is not None) else '',
            float(bfa_item.percentile) if (bfa_item and bfa_item.percentile is not None) else '',
            float(whtr_item.value) if whtr_item else '',
        ])

    return response

@login_required
def export_participant_pdf_view(request, participant_id):
    from django.shortcuts import get_object_or_404
    from .pdf_generator import generate_participant_pdf

    participant = get_object_or_404(
        Participant.objects.select_related('school__district__region'),
        pk=participant_id
    )

    pdf_buffer = generate_participant_pdf(participant)

    # Log audit event
    AuditLog.objects.create(
        user=request.user,
        action=AuditAction.EXPORT,
        model_name='IndividualParticipantPDF',
        object_id=str(participant.pk),
        object_repr=f"Individual Anthropometric PDF ({participant.study_code})",
        changes={'format': 'pdf'}
    )

    filename = f"ANTHRO_REPORT_{participant.study_code}_{datetime.now().strftime('%Y%m%d')}.pdf"
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response

