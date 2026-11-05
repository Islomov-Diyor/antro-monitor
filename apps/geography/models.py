from django.db import models
from django.utils.translation import gettext_lazy as _

class ResidenceType(models.TextChoices):
    URBAN = 'URBAN', _('Shahar (Urban)')
    RURAL = 'RURAL', _('Qishloq (Rural)')

class Region(models.Model):
    code = models.CharField(max_length=10, unique=True, verbose_name=_('Hudud kodi (ISO)'))
    name_uz = models.CharField(max_length=100, verbose_name=_("Nomi (O'zbekcha)"))
    name_ru = models.CharField(max_length=100, verbose_name=_('Nomi (Ruscha)'))
    name_en = models.CharField(max_length=100, verbose_name=_('Nomi (Inglizcha)'))

    class Meta:
        verbose_name = _('Viloyat / Hudud')
        verbose_name_plural = _('Viloyatlar / Hududlar')
        ordering = ['name_uz']

    def __str__(self):
        return f"{self.name_uz} ({self.code})"

class District(models.Model):
    region = models.ForeignKey(Region, on_delete=models.CASCADE, related_name='districts', verbose_name=_('Viloyat'))
    name_uz = models.CharField(max_length=100, verbose_name=_("Tuman/shahar nomi (O'zbekcha)"))
    name_ru = models.CharField(max_length=100, verbose_name=_('Tuman/shahar nomi (Ruscha)'))
    name_en = models.CharField(max_length=100, verbose_name=_('Tuman/shahar nomi (Inglizcha)'))

    class Meta:
        verbose_name = _('Tuman / Shahar')
        verbose_name_plural = _('Tumanlar / Shaharlar')
        ordering = ['name_uz']

    def __str__(self):
        return f"{self.name_uz} ({self.region.name_uz})"

class School(models.Model):
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='schools', verbose_name=_('Tuman / Shahar'))
    code = models.CharField(max_length=30, unique=True, verbose_name=_('Maktab kodi'))
    name = models.CharField(max_length=200, verbose_name=_('Maktab nomi / raqami'))
    residence_type = models.CharField(
        max_length=10,
        choices=ResidenceType.choices,
        default=ResidenceType.URBAN,
        verbose_name=_('Hudud turi')
    )

    class Meta:
        verbose_name = _('Maktab')
        verbose_name_plural = _('Maktablar')
        ordering = ['district', 'name']

    def __str__(self):
        return f"{self.name} - {self.district.name_uz} ({self.get_residence_type_display()})"

