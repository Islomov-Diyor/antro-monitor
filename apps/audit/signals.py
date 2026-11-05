from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import AuditLog, AuditAction
from .middleware import get_current_user, get_current_ip
from apps.participants.models import Participant, StudyVisit
from apps.participants.identity.models import ParticipantIdentity
from apps.measurements.models import AnthropometricValue
from apps.calculations.models import CalculatedResult
from apps.accounts.models import User

AUDITED_MODELS = [
    Participant,
    ParticipantIdentity,
    StudyVisit,
    AnthropometricValue,
    CalculatedResult,
    User,
]

@receiver(post_save)
def audit_post_save(sender, instance, created, **kwargs):
    if sender not in AUDITED_MODELS:
        return
    
    # Avoid recursive logging
    if sender == AuditLog:
        return

    action = AuditAction.CREATE if created else AuditAction.UPDATE
    user = get_current_user()
    ip = get_current_ip()

    try:
        AuditLog.objects.create(
            user=user,
            action=action,
            model_name=sender.__name__,
            object_id=str(instance.pk),
            object_repr=str(instance)[:250],
            changes={'status': 'created' if created else 'updated'},
            ip_address=ip
        )
    except Exception:
        pass

@receiver(post_delete)
def audit_post_delete(sender, instance, **kwargs):
    if sender not in AUDITED_MODELS:
        return
    if sender == AuditLog:
        return

    user = get_current_user()
    ip = get_current_ip()

    try:
        AuditLog.objects.create(
            user=user,
            action=AuditAction.DELETE,
            model_name=sender.__name__,
            object_id=str(instance.pk),
            object_repr=str(instance)[:250],
            changes={'status': 'deleted'},
            ip_address=ip
        )
    except Exception:
        pass

