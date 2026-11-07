from django.urls import reverse
from django.utils.translation import gettext_lazy as _

def global_context(request):
    """
    Supplies global context for the modern ANTHRO-MONITOR navigation and the 12-module speech-bubble grid.
    """
    module_cards = [
        {
            'id': 1,
            'title': _("O'quvchilar bazasi"),
            'en_title': "Participants registry",
            'desc': _("Ro'yxat, saralash, qidiruv va individual o'sish kartalari"),
            'icon': 'bi-people-fill',
            'border_color': '#2563EB', # Royal Blue
            'bg_light': '#EFF6FF',
            'url_name': 'participants:list',
        },
        {
            'id': 2,
            'title': _("Antropometrik o'lchovlar"),
            'en_title': "Measurement entry",
            'desc': _("Ko'p takrorli field o'lchovlari va jonli QC nazorati"),
            'icon': 'bi-rulers',
            'border_color': '#059669', # Emerald Green
            'bg_light': '#ECFDF5',
            'url_name': 'measurements:list',
        },
        {
            'id': 3,
            'title': _("Avtomatik hisoblash"),
            'en_title': "Automatic calculation",
            'desc': _("BMI, WHO 2007 Z-score, persentillar va morfologik indekslar"),
            'icon': 'bi-calculator-fill',
            'border_color': '#D97706', # Amber / Warm Gold
            'bg_light': '#FFFBEB',
            'url_name': 'calculations:overview',
        },
        {
            'id': 4,
            'title': _("Me'yorlar bazasi"),
            'en_title': "Reference standards",
            'desc': _("WHO 2007 (5-19 yosh) LMS va O'zbekiston milliy me'yorlari skaffoldi"),
            'icon': 'bi-journal-medical',
            'border_color': '#7C3AED', # Purple
            'bg_light': '#F5F3FF',
            'url_name': 'references:who_list',
        },
        {
            'id': 5,
            'title': _("Statistik tahlil"),
            'en_title': "Statistical analysis",
            'desc': _("Deskriptiv statistika, gipotezalar tekshiruvi (t-test, ANOVA) va regressiya"),
            'icon': 'bi-graph-up-arrow',
            'border_color': '#DC2626', # Crimson Red
            'bg_light': '#FEF2F2',
            'url_name': 'analytics:cross_sectional',
        },
        {
            'id': 6,
            'title': _("Dinamik monitoring"),
            'en_title': "Longitudinal monitoring",
            'desc': _("Individual o'sish traektoriyalari, yillik bo'y tezligi (MixedLM)"),
            'icon': 'bi-activity',
            'border_color': '#0891B2', # Cyan
            'bg_light': '#ECFEFF',
            'url_name': 'analytics:longitudinal',
        },
        {
            'id': 7,
            'title': _("Demografik ma'lumotlar"),
            'en_title': "Demographics & geography",
            'desc': _("Viloyat, tuman, maktablar va shahar/qishloq taqsimoti"),
            'icon': 'bi-geo-alt-fill',
            'border_color': '#4F46E5', # Indigo
            'bg_light': '#EEF2FF',
            'url_name': 'geography:overview',
        },
        {
            'id': 8,
            'title': _("Tekshirish usullari"),
            'en_title': "Measurement protocols",
            'desc': _("SOP protokollari, asboblar kalibratsiyasi va sifat nazorati (QC)"),
            'icon': 'bi-patch-check-fill',
            'border_color': '#0D9488', # Teal
            'bg_light': '#F0FDFA',
            'url_name': 'references:protocols',
        },
        {
            'id': 9,
            'title': _("Qo'shimcha ma'lumotlar"),
            'en_title': "Additional research data",
            'desc': _("Jismoniy faollik, ovqatlanish odatlari va ijtimoiy omillar"),
            'icon': 'bi-file-earmark-medical-fill',
            'border_color': '#EA580C', # Deep Orange
            'bg_light': '#FFF7ED',
            'url_name': 'participants:additional_data',
        },
        {
            'id': 10,
            'title': _("Tizim sozlamalari"),
            'en_title': "System settings",
            'desc': _("Foydalanuvchilar, 5 darajali RBAC rollar va til sozlamalari"),
            'icon': 'bi-gear-fill',
            'border_color': '#475569', # Slate
            'bg_light': '#F8FAFC',
            'url_name': 'accounts:user_list',
        },
        {
            'id': 11,
            'title': _("Ma'lumotlar xavfsizligi"),
            'en_title': "Audit log & consent",
            'desc': _("Audit jurnali, ota-ona rozilik xati holati va PII himoyasi"),
            'icon': 'bi-shield-lock-fill',
            'border_color': '#0284C7', # Sky Blue
            'bg_light': '#F0F9FF',
            'url_name': 'audit:list',
        },
        {
            'id': 12,
            'title': _("Ilmiy hisobotlar"),
            'en_title': "Reports & exports",
            'desc': _("Excel (openpyxl), CSV va PDF ilmiy hisobotlarni yuklab olish"),
            'icon': 'bi-file-earmark-spreadsheet-fill',
            'border_color': '#16A34A', # Forest Green
            'bg_light': '#F0FDF4',
            'url_name': 'reports:center',
        },
    ]

    return {
        'APP_TITLE': 'ANTHRO-MONITOR',
        'APP_SUBTITLE': 'SOMATOMETRIC CALCULATION',
        'APP_VERSION': 'v1.0.0-MVP',
        'MODULE_CARDS': module_cards,
    }

