import uuid
from decimal import Decimal
from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.geography.models import School

class SexChoices(models.TextChoices):
    MALE = 'M', _("O'g'il bola (Male)")
    FEMALE = 'F', _('Qiz bola (Female)')

class ConsentStatus(models.TextChoices):
    PENDING = 'PENDING', _('Kutilmoqda (Pending)')
    CONFIRMED = 'CONFIRMED', _('Tasdiqlangan (Confirmed)')
    REVOKED = 'REVOKED', _('Bekor qilingan (Revoked)')

class StudyType(models.TextChoices):
    CROSS_SECTIONAL = 'CROSS_SECTIONAL', _("Kesimli tadqiqot (Cross-sectional)")
    LONGITUDINAL = 'LONGITUDINAL', _("Dinamik tadqiqot (Longitudinal)")
    BOTH = 'BOTH', _("Aralash (Both)")

class Participant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    study_code = models.CharField(max_length=20, unique=True, verbose_name=_('Tadqiqot kodi (AM-XXXXXX)'))
    sex = models.CharField(max_length=1, choices=SexChoices.choices, verbose_name=_('Jinsi'))
    birth_date = models.DateField(verbose_name=_("Tug'ilgan sanasi"))
    school = models.ForeignKey(School, on_delete=models.PROTECT, related_name='participants', verbose_name=_('Maktab'))
    enrollment_date = models.DateField(verbose_name=_("Tadqiqotga qabul sanasi"))
    consent_status = models.CharField(
        max_length=20,
        choices=ConsentStatus.choices,
        default=ConsentStatus.PENDING,
        verbose_name=_('Rozilik xati holati')
    )
    study_type = models.CharField(
        max_length=20,
        choices=StudyType.choices,
        default=StudyType.BOTH,
        verbose_name=_('Tadqiqot shakli')
    )
    is_active = models.BooleanField(default=True, verbose_name=_('Faol'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Ishtirokchi')
        verbose_name_plural = _('Ishtirokchilar')
        ordering = ['study_code']

    def __str__(self):
        return f"{self.study_code} ({self.get_sex_display()})"

    @property
    def has_valid_consent(self):
        return self.consent_status == ConsentStatus.CONFIRMED

    @property
    def latest_visit(self):
        return self.visits.order_by('-visit_number').first()

    def get_age_years_at(self, date):
        """Approximate age in years for quick display."""
        diff = (date - self.birth_date).days
        return round(diff / 365.25, 1)

class StudyVisit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name='visits', verbose_name=_('Ishtirokchi'))
    visit_number = models.PositiveSmallIntegerField(default=1, verbose_name=_('Tashrif tartib raqami'))
    visit_date = models.DateField(verbose_name=_('Tashrif sanasi'))
    age_months_exact = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        editable=False,
        verbose_name=_('Yosh (aniq oylarda)')
    )
    notes = models.TextField(blank=True, verbose_name=_('Qo\'shimcha izohlar'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Tadqiqot tashrifi')
        verbose_name_plural = _('Tadqiqot tashriflari')
        unique_together = ('participant', 'visit_number')
        ordering = ['participant', 'visit_number']

    def save(self, *args, **kwargs):
        # Calculate exact age in months: difference in days divided by mean month length 30.4375
        days_diff = (self.visit_date - self.participant.birth_date).days
        months = Decimal(days_diff) / Decimal('30.4375')
        self.age_months_exact = round(months, 2)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.participant.study_code} - Tashrif #{self.visit_number} ({self.visit_date})"


class PhysicalActivityLevel(models.TextChoices):
    LOW = 'LOW', _('Kam harakat (<3 soat/hafta)')
    MODERATE = 'MODERATE', _("O'rtacha faol (3-6 soat/hafta)")
    HIGH = 'HIGH', _('Yuqori faol (>6 soat/hafta, sport seksiyalari)')


class AdditionalResearchData(models.Model):
    """
    Module 9: Additional research data collected per visit
    (Physical activity, screen time, sports, sleep, dietary notes).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    visit = models.OneToOneField(
        StudyVisit,
        on_delete=models.CASCADE,
        related_name='additional_data',
        verbose_name=_('Tadqiqot tashrifi')
    )
    physical_activity_level = models.CharField(
        max_length=20,
        choices=PhysicalActivityLevel.choices,
        default=PhysicalActivityLevel.MODERATE,
        verbose_name=_('Jismoniy faollik darajasi')
    )
    sports_hours_per_week = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=Decimal('3.0'),
        verbose_name=_("Sport bilan shug'ullanish (soat/hafta)")
    )
    screen_time_hours_per_day = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=Decimal('2.5'),
        verbose_name=_("Gadjet / ekran vaqti (soat/kun)")
    )
    sleep_hours_per_day = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=Decimal('8.5'),
        verbose_name=_("Uyqu davomiyligi (soat/kun)")
    )
    dietary_notes = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_('Ovqatlanish odatlari')
    )
    chronic_conditions = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_('Surunkali kasalliklar / Anamnez')
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Qo'shimcha tadqiqot ma'lumotlari")
        verbose_name_plural = _("Qo'shimcha tadqiqot ma'lumotlari")

    def __str__(self):
        return f"{self.visit.participant.study_code} v{self.visit.visit_number} - {self.get_physical_activity_level_display()}"


