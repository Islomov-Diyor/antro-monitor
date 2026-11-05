from decimal import Decimal
from django.db import models
from django.utils.translation import gettext_lazy as _

class IndicatorChoices(models.TextChoices):
    HEIGHT_FOR_AGE = 'HEIGHT_FOR_AGE', _('Bo\'y uzunligi / Yosh (Height-for-age)')
    BMI_FOR_AGE = 'BMI_FOR_AGE', _('Tana vazni indeksi / Yosh (BMI-for-age)')
    WEIGHT_FOR_AGE = 'WEIGHT_FOR_AGE', _('Tana vazni / Yosh (Weight-for-age, <10 yosh)')

class CurveModelType(models.TextChoices):
    LMS = 'LMS', _('LMS (Cole & Green)')
    GAMLSS = 'GAMLSS', _('GAMLSS')
    QUANTILE_REGRESSION = 'QUANTILE_REGRESSION', _('Quantile Regression')

class ApprovalStatus(models.TextChoices):
    EXPERIMENTAL = 'EXPERIMENTAL', _('Dastlabki sinov (Experimental)')
    PEER_REVIEW = 'PEER_REVIEW', _('Ekspert ko\'rigida (Peer-review)')
    OFFICIAL = 'OFFICIAL', _('Rasmiy tasdiqlangan (Official)')

class WhoReferenceLms(models.Model):
    """
    Official WHO 2007 Growth Reference LMS Parameters (5-19 years / 61-228 months).
    Never hardcoded from memory; imported directly from official WHO data files.
    """
    indicator = models.CharField(max_length=30, choices=IndicatorChoices.choices, verbose_name=_('Ko\'rsatkich'))
    sex = models.CharField(max_length=1, choices=[('M', _('Male')), ('F', _('Female'))], verbose_name=_('Jinsi'))
    age_months = models.PositiveSmallIntegerField(verbose_name=_('Yosh (oylarda)'))
    L = models.DecimalField(max_digits=10, decimal_places=5, verbose_name=_('L (Box-Cox quvvati)'))
    M = models.DecimalField(max_digits=10, decimal_places=5, verbose_name=_('M (Mediana)'))
    S = models.DecimalField(max_digits=10, decimal_places=5, verbose_name=_('S (Variatsiya koeffitsiyenti)'))
    version = models.CharField(max_length=20, default='2007', verbose_name=_('Standart versiyasi'))

    class Meta:
        verbose_name = _('JSST (WHO) LMS standarti')
        verbose_name_plural = _('JSST (WHO) LMS standartlari')
        unique_together = ('indicator', 'sex', 'age_months', 'version')
        ordering = ['indicator', 'sex', 'age_months']

    def __str__(self):
        return f"WHO {self.indicator} [{self.sex}] {self.age_months}m: L={self.L}, M={self.M}, S={self.S}"

class NationalReferenceCurve(models.Model):
    """
    Scaffold for Uzbekistan National Anthropometric Reference Curves (PhD Biology study output).
    Separated strictly from WHO references.
    """
    indicator = models.CharField(max_length=30, choices=IndicatorChoices.choices, verbose_name=_('Ko\'rsatkich'))
    sex = models.CharField(max_length=1, choices=[('M', _('Male')), ('F', _('Female'))], verbose_name=_('Jinsi'))
    age_months = models.PositiveSmallIntegerField(verbose_name=_('Yosh (oylarda)'))
    L = models.DecimalField(max_digits=10, decimal_places=5, verbose_name=_('L'))
    M = models.DecimalField(max_digits=10, decimal_places=5, verbose_name=_('M'))
    S = models.DecimalField(max_digits=10, decimal_places=5, verbose_name=_('S'))
    version = models.CharField(max_length=50, default='UZ_PRELIMINARY_2026', verbose_name=_('Milliy me\'yor versiyasi'))
    model_type = models.CharField(
        max_length=30,
        choices=CurveModelType.choices,
        default=CurveModelType.LMS,
        verbose_name=_('Statistik model')
    )
    approval_status = models.CharField(
        max_length=30,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.EXPERIMENTAL,
        verbose_name=_('Tasdiqlanganlik holati')
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Milliy me\'yor egri chizig\'i')
        verbose_name_plural = _('Milliy me\'yor egri chiziqlari')
        unique_together = ('indicator', 'sex', 'age_months', 'version')
        ordering = ['indicator', 'sex', 'age_months']

    def __str__(self):
        return f"UZ National {self.indicator} [{self.sex}] {self.age_months}m ({self.version})"

class ResearchProtocol(models.Model):
    title = models.CharField(max_length=250, verbose_name=_('Protokol nomi'))
    version = models.CharField(max_length=30, verbose_name=_('Protokol versiyasi'))
    approval_date = models.DateField(verbose_name=_('Tasdiqlangan sana'))
    approval_status = models.CharField(
        max_length=20,
        choices=[('ACTIVE', _('Faol')), ('SUPERSEDED', _('Eskirgan'))],
        default='ACTIVE',
        verbose_name=_('Holati')
    )
    description = models.TextField(blank=True, verbose_name=_('Tavsif va metodologiya'))

    class Meta:
        verbose_name = _('Ilmiy-tadqiqot protokoli')
        verbose_name_plural = _('Ilmiy-tadqiqot protokollari')

    def __str__(self):
        return f"{self.title} (v{self.version})"

