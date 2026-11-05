import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.participants.models import StudyVisit

class CalculatedResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    visit = models.ForeignKey(
        StudyVisit,
        on_delete=models.CASCADE,
        related_name='calculated_results',
        verbose_name=_('Tashrif')
    )
    indicator_code = models.CharField(max_length=50, verbose_name=_('Ko\'rsatkich kodi'))
    indicator_name = models.CharField(max_length=150, blank=True, verbose_name=_('Ko\'rsatkich nomi'))
    value = models.DecimalField(max_digits=8, decimal_places=3, verbose_name=_('Hisoblangan qiymat'))
    unit = models.CharField(max_length=20, blank=True, verbose_name=_('Birlik'))
    z_score = models.DecimalField(max_digits=6, decimal_places=3, null=True, blank=True, verbose_name=_('Z-score (SD)'))
    percentile = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, verbose_name=_('Persentil (%)'))
    classification = models.CharField(max_length=100, blank=True, verbose_name=_('Antropometrik baholash'))
    reference_version = models.CharField(max_length=50, default='WHO_2007', verbose_name=_('Me\'yoriy standart versiyasi'))
    algorithm_version = models.CharField(max_length=30, default='ANTHRO_ALGO_1.0.0', verbose_name=_('Algoritm versiyasi'))
    calculated_at = models.DateTimeField(auto_now=True, verbose_name=_('Hisoblangan vaqt'))

    class Meta:
        verbose_name = _('Hisoblangan ilmiy natija')
        verbose_name_plural = _('Hisoblangan ilmiy natijalar')
        unique_together = ('visit', 'indicator_code')
        ordering = ['visit', 'indicator_code']

    def __str__(self):
        z_str = f", Z={self.z_score}" if self.z_score is not None else ""
        return f"{self.visit.participant.study_code} - {self.indicator_code}: {self.value} {self.unit}{z_str}"

