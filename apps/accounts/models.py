from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _

class UserRole(models.TextChoices):
    SUPER_ADMIN = 'SUPER_ADMIN', _('Bosh administrator')
    SCIENTIFIC_SUPERVISOR = 'SCIENTIFIC_SUPERVISOR', _('Ilmiy rahbar')
    RESEARCHER = 'RESEARCHER', _('Tadqiqotchi')
    REGIONAL_OPERATOR = 'REGIONAL_OPERATOR', _('Hududiy operator')
    STATISTICIAN = 'STATISTICIAN', _('Biostatistik mutaxassis')

class User(AbstractUser):
    role = models.CharField(
        max_length=30,
        choices=UserRole.choices,
        default=UserRole.RESEARCHER,
        verbose_name=_('Tizimdagi roli')
    )
    phone = models.CharField(max_length=30, blank=True, verbose_name=_('Telefon raqami'))
    institution = models.CharField(max_length=150, blank=True, verbose_name=_('Ilmiy muassasa / Tashkilot'))
    assigned_region = models.ForeignKey(
        'geography.Region',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_users',
        verbose_name=_('Biriktirilgan hudud')
    )

    class Meta:
        verbose_name = _('Foydalanuvchi')
        verbose_name_plural = _('Foydalanuvchilar')

    def __str__(self):
        full_name = self.get_full_name()
        return f"{full_name or self.username} ({self.get_role_display()})"

    @property
    def is_super_admin(self):
        return self.is_superuser or self.role == UserRole.SUPER_ADMIN

    @property
    def is_supervisor(self):
        return self.is_super_admin or self.role == UserRole.SCIENTIFIC_SUPERVISOR

    @property
    def is_researcher(self):
        return self.is_super_admin or self.role in [UserRole.SCIENTIFIC_SUPERVISOR, UserRole.RESEARCHER]

    @property
    def is_regional_operator(self):
        return self.role == UserRole.REGIONAL_OPERATOR

    @property
    def is_statistician(self):
        return self.is_super_admin or self.role == UserRole.STATISTICIAN

    @property
    def can_view_pii(self):
        """Child PII (First/Last name, parent phone) is restricted ONLY to Super Admin."""
        return self.is_super_admin

    def can_access_region(self, region):
        """Regional Operators can only access their assigned region."""
        if self.is_super_admin or self.is_supervisor or self.is_statistician:
            return True
        if self.is_regional_operator:
            return self.assigned_region_id == (region.id if hasattr(region, 'id') else region)
        return True

