from django.apps import AppConfig

class IdentityConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.participants.identity'
    verbose_name = "Ishtirokchilar maxfiy shaxsiy ma'lumotlari (PII - Faqat Super Admin)"

