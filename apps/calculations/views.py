from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from .models import CalculatedResult
from .calculator import ScientificCalculationService
from apps.participants.models import StudyVisit

@login_required
def calculations_overview_view(request):
    results = CalculatedResult.objects.select_related(
        'visit__participant__school__district__region'
    ).order_by('-calculated_at')[:100]

    return render(request, 'calculations/overview.html', {
        'results': results,
    })

@login_required
def recalculate_visit_view(request, visit_id):
    visit = get_object_or_404(StudyVisit, pk=visit_id)
    ScientificCalculationService.calculate_for_visit(visit)
    messages.success(request, _(f"Tashrif #{visit.visit_number} uchun barcha hisob-kitoblar qaytadan muvaffaqiyatli bajarildi."))
    return redirect('participants:detail', pk=visit.participant.pk)

