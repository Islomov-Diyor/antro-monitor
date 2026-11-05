from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from .models import MeasurementType, Instrument, AnthropometricValue, QualityStatus
from .services import MeasurementQCService
from apps.participants.models import StudyVisit
from apps.calculations.calculator import ScientificCalculationService

@login_required
def measurement_entry_view(request, visit_id):
    visit = get_object_or_404(StudyVisit.objects.select_related('participant__school__district__region'), pk=visit_id)
    participant = visit.participant

    # Access control
    if not request.user.can_access_region(participant.school.district.region):
        messages.error(request, _("Siz faqat o'zingizga biriktirilgan hududdagi o'quvchilar o'lchovlarini kiritishingiz mumkin."))
        return redirect('participants:list')

    if not participant.has_valid_consent:
        messages.error(request, _("Diqqat: Ushbu ishtirokchi uchun ota-ona rozilik xati tasdiqlanmagan!"))
        return redirect('participants:detail', pk=participant.pk)

    measurement_types = MeasurementType.objects.filter(is_active=True).order_by('display_order', 'id')
    instruments = Instrument.objects.all()

    # Existing values mapped by (measurement_type_id, replicate_number)
    existing_vals = {}
    for val in visit.anthropometric_values.all():
        existing_vals[(val.measurement_type_id, val.replicate_number)] = val

    if request.method == 'POST':
        saved_count = 0
        operator = request.user
        default_instrument_id = request.POST.get('default_instrument')
        default_inst = Instrument.objects.filter(id=default_instrument_id).first() if default_instrument_id else None

        for mtype in measurement_types:
            r1_str = request.POST.get(f"m_{mtype.id}_r1", '').strip()
            r2_str = request.POST.get(f"m_{mtype.id}_r2", '').strip()
            r3_str = request.POST.get(f"m_{mtype.id}_r3", '').strip()

            replicates = []
            for r_num, r_str in [(1, r1_str), (2, r2_str), (3, r3_str)]:
                if r_str:
                    try:
                        v = Decimal(r_str)
                        replicates.append((r_num, v))
                    except Exception:
                        pass

            if replicates:
                # Evaluate QC status
                vals_list = [r[1] for r in replicates]
                _, qc_status, _ = MeasurementQCService.resolve_final_value(mtype, vals_list)

                for r_num, val_dec in replicates:
                    AnthropometricValue.objects.update_or_create(
                        visit=visit,
                        measurement_type=mtype,
                        replicate_number=r_num,
                        defaults={
                            'value': val_dec,
                            'instrument': default_inst,
                            'operator': operator,
                            'quality_status': qc_status,
                        }
                    )
                    saved_count += 1

        # Automatically execute scientific calculations (derived indices & WHO Z-scores)
        ScientificCalculationService.calculate_for_visit(visit)

        messages.success(request, _(f"Antropometrik o'lchovlar muvaffaqiyatli saqlandi ({saved_count} ta qiymat). Barcha Z-score va persentillar avtomatik hisoblandi."))
        return redirect('participants:detail', pk=participant.pk)

    # Prepare form rows
    types_with_data = []
    for mtype in measurement_types:
        r1_obj = existing_vals.get((mtype.id, 1))
        r2_obj = existing_vals.get((mtype.id, 2))
        r3_obj = existing_vals.get((mtype.id, 3))
        types_with_data.append({
            'mtype': mtype,
            'r1': r1_obj.value if r1_obj else '',
            'r2': r2_obj.value if r2_obj else '',
            'r3': r3_obj.value if r3_obj else '',
            'has_r3': bool(r3_obj),
        })

    return render(request, 'measurements/entry.html', {
        'visit': visit,
        'participant': participant,
        'types_with_data': types_with_data,
        'instruments': instruments,
    })

@login_required
def measurement_types_list(request):
    types = MeasurementType.objects.all().order_by('category', 'display_order')
    instruments = Instrument.objects.all()
    return render(request, 'measurements/types_list.html', {
        'types': types,
        'instruments': instruments,
    })

