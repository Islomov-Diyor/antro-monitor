import uuid
from decimal import Decimal
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from apps.participants.models import StudyVisit

class MeasurementCategory(models.TextChoices):
    BODY_SIZE = 'BODY_SIZE', _("Tana o'lchamlari (Body Size)")
    CIRCUMFERENCE = 'CIRCUMFERENCE', _('Aylanalar (Circumference)')
    SKINFOLD = 'SKINFOLD', _('Teri-yog\' burmalari (Skinfold)')
    DERIVED = 'DERIVED', _('Hisoblangan ko\'rsatkichlar (Derived)')

class MeasurementType(models.Model):
    code = models.CharField(max_length=50, unique=True, verbose_name=_('Texnik kod (o\'zgarmas)'))
    name_uz = models.CharField(max_length=150, verbose_name=_("Nomi (O'zbekcha)"))
    name_ru = models.CharField(max_length=150, verbose_name=_('Nomi (Ruscha)'))
    name_en = models.CharField(max_length=150, verbose_name=_('Nomi (Inglizcha)'))
    unit = models.CharField(max_length=20, verbose_name=_('O\'lchov birligi'))
    precision_digits = models.PositiveSmallIntegerField(default=1, verbose_name=_('Aniqlik darajasi (kasr qismi)'))
    category = models.CharField(
        max_length=20,
        choices=MeasurementCategory.choices,
        default=MeasurementCategory.BODY_SIZE,
        verbose_name=_('Kategoriya')
    )
    tolerance_limit = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.5'),
        verbose_name=_('Maksimal ruxsat etilgan farq (QC tolerance)')
    )
    min_plausible_value = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name=_('Minimal biologik ehtimolli qiymat')
    )
    max_plausible_value = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name=_('Maksimal biologik ehtimolli qiymat')
    )
    display_order = models.PositiveSmallIntegerField(default=0, verbose_name=_('Tartib raqami'))
    is_active = models.BooleanField(default=True, verbose_name=_('Faol'))

    class Meta:
        verbose_name = _('O\'lchov turi')
        verbose_name_plural = _('O\'lchov turlari')
        ordering = ['display_order', 'code']

    def __str__(self):
        return f"{self.name_uz} ({self.code}) [{self.unit}]"

class Instrument(models.Model):
    name = models.CharField(max_length=150, verbose_name=_('Asbob nomi'))
    instrument_type = models.CharField(max_length=100, verbose_name=_('Asbob turi (stadiometr, tarozi, kaliper...)'))
    serial_number = models.CharField(max_length=100, blank=True, verbose_name=_('Zavod seriya raqami'))
    calibration_date = models.DateField(null=True, blank=True, verbose_name=_('Oxirgi kalibrlash sanasi'))
    calibration_due_date = models.DateField(null=True, blank=True, verbose_name=_('Navbatdagi kalibrlash sanasi'))
    notes = models.TextField(blank=True, verbose_name=_('Texnik holat izohi'))

    class Meta:
        verbose_name = _('O\'lchov asbobi')
        verbose_name_plural = _('O\'lchov asboblari')

    def __str__(self):
        return f"{self.name} ({self.serial_number or 'No SN'})"

class QualityStatus(models.TextChoices):
    VALID = 'VALID', _('Qoniqarli (Valid)')
    REPLICATE_MISMATCH = 'REPLICATE_MISMATCH', _('Takror o\'lchovlar farqi yuqori (Mismatch)')
    OUT_OF_RANGE_SUSPICIOUS = 'OUT_OF_RANGE_SUSPICIOUS', _('Shubhali qiymat (Out of plausible range)')

class AnthropometricValue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    visit = models.ForeignKey(
        StudyVisit,
        on_delete=models.CASCADE,
        related_name='anthropometric_values',
        verbose_name=_('Tashrif')
    )
    measurement_type = models.ForeignKey(
        MeasurementType,
        on_delete=models.PROTECT,
        related_name='values',
        verbose_name=_('O\'lchov turi')
    )
    replicate_number = models.PositiveSmallIntegerField(default=1, verbose_name=_('Takror raqami (1, 2, 3)'))
    value = models.DecimalField(max_digits=6, decimal_places=2, verbose_name=_('O\'lchangan qiymat'))
    instrument = models.ForeignKey(
        Instrument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='measurements',
        verbose_name=_('Qo\'llanilgan asbob')
    )
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recorded_measurements',
        verbose_name=_('O\'lchovchi mutaxassis')
    )
    measured_at = models.DateTimeField(auto_now_add=True, verbose_name=_('O\'lchangan vaqt'))
    quality_status = models.CharField(
        max_length=30,
        choices=QualityStatus.choices,
        default=QualityStatus.VALID,
        verbose_name=_('Sifat holati')
    )

    class Meta:
        verbose_name = _('Antropometrik o\'lchov qiymati')
        verbose_name_plural = _('Antropometrik o\'lchov qiymatlari')
        unique_together = ('visit', 'measurement_type', 'replicate_number')
        ordering = ['visit', 'measurement_type__display_order', 'replicate_number']

    def __str__(self):
        return f"{self.visit.participant.study_code} - {self.measurement_type.code} [R{self.replicate_number}]: {self.value} {self.measurement_type.unit}"

