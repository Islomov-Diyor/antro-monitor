from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Participant, StudyVisit, ConsentStatus
from apps.participants.identity.models import ParticipantIdentity
from apps.geography.models import Region, District, School

class ParticipantForm(forms.ModelForm):
    # Cascading selection fields
    region = forms.ModelChoiceField(
        queryset=Region.objects.all(),
        required=True,
        label=_('Viloyat'),
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_region'})
    )
    district = forms.ModelChoiceField(
        queryset=District.objects.none(),
        required=True,
        label=_('Tuman / Shahar'),
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_district'})
    )

    # Optional PII fields (only saved if user is super admin)
    first_name = forms.CharField(max_length=100, required=False, label=_("O'quvchi ismi (PII)"), widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=100, required=False, label=_("O'quvchi familiyasi (PII)"), widget=forms.TextInput(attrs={'class': 'form-control'}))
    contact_phone = forms.CharField(max_length=30, required=False, label=_("Ota-ona telefoni (PII)"), widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Participant
        fields = [
            'study_code', 'sex', 'birth_date', 'school',
            'enrollment_date', 'consent_status', 'study_type', 'is_active'
        ]
        widgets = {
            'study_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'AM-000001'}),
            'sex': forms.Select(attrs={'class': 'form-select'}),
            'birth_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'school': forms.Select(attrs={'class': 'form-select', 'id': 'id_school'}),
            'enrollment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'consent_status': forms.Select(attrs={'class': 'form-select', 'id': 'id_consent_status'}),
            'study_type': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk and self.instance.school_id:
            school = self.instance.school
            self.fields['region'].initial = school.district.region
            self.fields['district'].queryset = District.objects.filter(region=school.district.region)
            self.fields['district'].initial = school.district
            self.fields['school'].queryset = School.objects.filter(district=school.district)
        elif 'region' in self.data:
            try:
                region_id = int(self.data.get('region'))
                self.fields['district'].queryset = District.objects.filter(region_id=region_id)
            except (ValueError, TypeError):
                pass
            if 'district' in self.data:
                try:
                    district_id = int(self.data.get('district'))
                    self.fields['school'].queryset = School.objects.filter(district_id=district_id)
                except (ValueError, TypeError):
                    pass
        elif user and user.is_regional_operator and user.assigned_region:
            self.fields['region'].queryset = Region.objects.filter(id=user.assigned_region_id)
            self.fields['region'].initial = user.assigned_region
            self.fields['district'].queryset = District.objects.filter(region=user.assigned_region)

        # Pre-fill identity if Super Admin
        if user and user.is_super_admin and self.instance and self.instance.pk:
            if hasattr(self.instance, 'identity'):
                self.fields['first_name'].initial = self.instance.identity.first_name
                self.fields['last_name'].initial = self.instance.identity.last_name
                self.fields['contact_phone'].initial = self.instance.identity.contact_phone

    def clean(self):
        cleaned_data = super().clean()
        consent = cleaned_data.get('consent_status')
        if consent != ConsentStatus.CONFIRMED:
            self.add_error('consent_status', _("Diqqat: Ota-onaning yozma rozilik xati tasdiqlanmaguncha ishtirokchi ma'lumotlarini to'liq saqlash va o'lchov olish mumkin emas!"))
        return cleaned_data

class StudyVisitForm(forms.ModelForm):
    class Meta:
        model = StudyVisit
        fields = ['visit_number', 'visit_date', 'notes']
        widgets = {
            'visit_number': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'visit_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('Tashrif bo\'yicha izohlar...')}),
        }

