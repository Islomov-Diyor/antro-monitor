from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class AuditAction(models.TextChoices):
    CREATE = 'CREATE', _('Yaratish (Create)')
    UPDATE = 'UPDATE', _('O\'zgartirish (Update)')
    DELETE = 'DELETE', _('O\'chirish (Delete)')
    LOGIN = 'LOGIN', _('Tizimga kirish (Login)')
    EXPORT = 'EXPORT', _('Ma\'lumotlarni eksport qilish (Export)')

class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        verbose_name=_('Foydalanuvchi')
    )
    action = models.CharField(max_length=20, choices=AuditAction.choices, verbose_name=_('Harakat turi'))
    model_name = models.CharField(max_length=100, verbose_name=_('Model nomi'))
    object_id = models.CharField(max_length=100, verbose_name=_('Obyekt ID'))
    object_repr = models.CharField(max_length=255, blank=True, verbose_name=_('Obyekt matni'))
    changes = models.JSONField(default=dict, blank=True, verbose_name=_('O\'zgarishlar (Diff)'))
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name=_('IP-manzil'))
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name=_('Sana va vaqt'))

    class Meta:
        verbose_name = _('Audit yozuvi')
        verbose_name_plural = _('Audit jurnali')
        ordering = ['-timestamp']

    def __str__(self):
        user_str = self.user.username if self.user else "System"
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] {user_str} - {self.action} on {self.model_name}:{self.object_id}"

