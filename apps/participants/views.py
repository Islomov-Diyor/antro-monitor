import json
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy, reverse
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.db.models import Q, Avg
from .models import Participant, StudyVisit, ConsentStatus, AdditionalResearchData, PhysicalActivityLevel
from .forms import ParticipantForm, StudyVisitForm
from apps.participants.identity.models import ParticipantIdentity
from apps.geography.models import Region, District, School
from apps.calculations.models import CalculatedResult
from apps.measurements.models import AnthropometricValue
from apps.references.models import WhoReferenceLms

class ParticipantListView(LoginRequiredMixin, ListView):
    model = Participant
    template_name = 'participants/list.html'
    context_object_name = 'participants'
    paginate_by = 25

    def get_queryset(self):
        user = self.request.user
        qs = Participant.objects.select_related('school__district__region').prefetch_related('visits').all()

        # Regional operator isolation
        if user.is_regional_operator and user.assigned_region_id:
            qs = qs.filter(school__district__region_id=user.assigned_region_id)

        # Search query
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(study_code__icontains=q)

        # Filters
        region_id = self.request.GET.get('region')
        if region_id and not user.is_regional_operator:
            qs = qs.filter(school__district__region_id=region_id)

        sex = self.request.GET.get('sex')
        if sex:
            qs = qs.filter(sex=sex)

        consent = self.request.GET.get('consent')
        if consent:
            qs = qs.filter(consent_status=consent)

        study_type = self.request.GET.get('study_type')
        if study_type:
            qs = qs.filter(study_type=study_type)

        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['regions'] = Region.objects.all()
        ctx['selected_region'] = self.request.GET.get('region', '')
        ctx['selected_sex'] = self.request.GET.get('sex', '')
        ctx['selected_consent'] = self.request.GET.get('consent', '')
        ctx['selected_study_type'] = self.request.GET.get('study_type', '')
        ctx['q'] = self.request.GET.get('q', '')
        return ctx

class ParticipantDetailView(LoginRequiredMixin, DetailView):
    model = Participant
    template_name = 'participants/detail.html'
    context_object_name = 'participant'

    def get_queryset(self):
        user = self.request.user
        qs = Participant.objects.select_related('school__district__region')
        if user.is_super_admin:
            qs = qs.prefetch_related('identity')
        if user.is_regional_operator and user.assigned_region_id:
            qs = qs.filter(school__district__region_id=user.assigned_region_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        participant = self.object
        visits = participant.visits.prefetch_related('calculated_results', 'anthropometric_values__measurement_type').order_by('visit_number')
        ctx['visits'] = visits

        # Chart.js data: Height and BMI trajectory along with WHO percentiles
        visit_points = []
        for v in visits:
            res_dict = {r.indicator_code: r for r in v.calculated_results.all()}
            h_res = res_dict.get('HEIGHT_FOR_AGE_Z')
            bmi_res = res_dict.get('BMI_FOR_AGE_Z')
            visit_points.append({
                'visit_number': v.visit_number,
                'date': v.visit_date.strftime('%Y-%m-%d'),
                'age_months': float(v.age_months_exact),
                'height': float(h_res.value) if h_res else None,
                'height_z': float(h_res.z_score) if (h_res and h_res.z_score is not None) else None,
                'bmi': float(bmi_res.value) if bmi_res else None,
                'bmi_z': float(bmi_res.z_score) if (bmi_res and bmi_res.z_score is not None) else None,
            })
        ctx['visit_points_json'] = json.dumps(visit_points)

        # WHO reference curves background curves for this participant's sex
        # Load LMS for height and BMI across ages 61-228 months
        hfa_lms = list(WhoReferenceLms.objects.filter(
            indicator='HEIGHT_FOR_AGE', sex=participant.sex
        ).order_by('age_months').values('age_months', 'L', 'M', 'S'))
        
        bmi_lms = list(WhoReferenceLms.objects.filter(
            indicator='BMI_FOR_AGE', sex=participant.sex
        ).order_by('age_months').values('age_months', 'L', 'M', 'S'))

        def compute_percentiles(lms_list):
            # P3 (z=-1.88079), P15 (z=-1.03643), P50 (z=0), P85 (z=1.03643), P97 (z=1.88079)
            z_levels = {'p3': -1.88079, 'p15': -1.03643, 'p50': 0.0, 'p85': 1.03643, 'p97': 1.88079}
            out = []
            for item in lms_list:
                age = item['age_months']
                L = float(item['L'])
                M = float(item['M'])
                S = float(item['S'])
                row = {'age_months': age, 'age_years': round(age / 12.0, 1)}
                for k, z in z_levels.items():
                    if abs(L) < 1e-7:
                        import math
                        val = M * math.exp(S * z)
                    else:
                        val = M * ((1.0 + L * S * z) ** (1.0 / L))
                    row[k] = round(val, 2)
                out.append(row)
            return out

        ctx['hfa_curves_json'] = json.dumps(compute_percentiles(hfa_lms))
        ctx['bmi_curves_json'] = json.dumps(compute_percentiles(bmi_lms))

        return ctx

class ParticipantCreateView(LoginRequiredMixin, CreateView):
    model = Participant
    form_class = ParticipantForm
    template_name = 'participants/form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        participant = form.save()

        # Save restricted PII if user is Super Admin and provided
        if self.request.user.is_super_admin:
            fn = form.cleaned_data.get('first_name', '').strip()
            ln = form.cleaned_data.get('last_name', '').strip()
            phone = form.cleaned_data.get('contact_phone', '').strip()
            if fn or ln or phone:
                ParticipantIdentity.objects.create(
                    participant=participant,
                    first_name=fn,
                    last_name=ln,
                    contact_phone=phone
                )

        messages.success(self.request, _("Ishtirokchi muvaffaqiyatli ro'yxatga olindi."))
        return redirect('participants:detail', pk=participant.pk)

class ParticipantUpdateView(LoginRequiredMixin, UpdateView):
    model = Participant
    form_class = ParticipantForm
    template_name = 'participants/form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        participant = form.save()
        if self.request.user.is_super_admin:
            fn = form.cleaned_data.get('first_name', '').strip()
            ln = form.cleaned_data.get('last_name', '').strip()
            phone = form.cleaned_data.get('contact_phone', '').strip()
            identity, _ = ParticipantIdentity.objects.get_or_create(participant=participant)
            identity.first_name = fn
            identity.last_name = ln
            identity.contact_phone = phone
            identity.save()

        messages.success(self.request, _("Ishtirokchi ma'lumotlari yangilandi."))
        return redirect('participants:detail', pk=participant.pk)

class StudyVisitCreateView(LoginRequiredMixin, CreateView):
    model = StudyVisit
    form_class = StudyVisitForm
    template_name = 'participants/visit_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.participant = get_object_or_404(Participant, pk=kwargs['participant_id'])
        if not self.participant.has_valid_consent:
            messages.error(request, _("Diqqat: Ushbu ishtirokchi uchun rozilik xati tasdiqlanmagan!"))
            return redirect('participants:detail', pk=self.participant.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        latest = self.participant.visits.order_by('-visit_number').first()
        initial['visit_number'] = (latest.visit_number + 1) if latest else 1
        return initial

    def form_valid(self, form):
        visit = form.save(commit=False)
        visit.participant = self.participant
        visit.save()
        messages.success(self.request, _("Tashrif qayd etildi. Endi antropometrik o'lchovlarni kiritishingiz mumkin."))
        return redirect('measurements:entry', visit_id=visit.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['participant'] = self.participant
        return ctx


class AdditionalDataListView(LoginRequiredMixin, ListView):
    model = AdditionalResearchData
    template_name = 'participants/additional_data_list.html'
    context_object_name = 'records'
    paginate_by = 25

    def get_queryset(self):
        user = self.request.user
        qs = AdditionalResearchData.objects.select_related(
            'visit__participant__school__district__region'
        ).order_by('-recorded_at')

        if user.is_regional_operator and user.assigned_region_id:
            qs = qs.filter(visit__participant__school__district__region_id=user.assigned_region_id)

        activity = self.request.GET.get('activity')
        if activity:
            qs = qs.filter(physical_activity_level=activity)

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(visit__participant__study_code__icontains=q)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        all_recs = self.get_queryset()
        
        # Summary statistics
        if all_recs.exists():
            avg_sport = all_recs.aggregate(models.Avg('sports_hours_per_week'))['sports_hours_per_week__avg'] or 0
            avg_screen = all_recs.aggregate(models.Avg('screen_time_hours_per_day'))['screen_time_hours_per_day__avg'] or 0
            avg_sleep = all_recs.aggregate(models.Avg('sleep_hours_per_day'))['sleep_hours_per_day__avg'] or 0
            ctx['avg_sport'] = round(float(avg_sport), 1)
            ctx['avg_screen'] = round(float(avg_screen), 1)
            ctx['avg_sleep'] = round(float(avg_sleep), 1)
        else:
            ctx['avg_sport'] = 0
            ctx['avg_screen'] = 0
            ctx['avg_sleep'] = 0

        ctx['activity_choices'] = PhysicalActivityLevel.choices
        ctx['selected_activity'] = self.request.GET.get('activity', '')
        ctx['q'] = self.request.GET.get('q', '')
        return ctx


