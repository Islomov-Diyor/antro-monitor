from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.participants.models import Participant

class ParticipantIdentity(models.Model):
    """
    RESTRICTED IDENTITY TABLE:
    Child name, surname, parent name, contact phone.
    Separated completely from study and analysis models.
    Accessible strictly to Super Admin.
    """
    participant = models.OneToOneField(
        Participant,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='identity',
        verbose_name=_('Tadqiqot ishtirokchisi')
    )
    first_name = models.CharField(max_length=100, verbose_name=_('Ismi'))
    last_name = models.CharField(max_length=100, verbose_name=_('Familiyasi'))
    parent_name = models.CharField(max_length=100, blank=True, verbose_name=_('Otasining/Onasining ismi'))
    contact_phone = models.CharField(max_length=30, blank=True, verbose_name=_('Aloqa telefoni'))
    national_id_hash = models.CharField(max_length=128, blank=True, verbose_name=_('Metrika / JShShIR xeshi'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Ishtirokchi shaxsiy identifikatori')
        verbose_name_plural = _('Ishtirokchilar shaxsiy identifikatorlari')

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.participant.study_code})"

