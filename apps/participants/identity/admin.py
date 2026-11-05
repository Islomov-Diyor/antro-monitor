from django.contrib import admin
from .models import ParticipantIdentity

@admin.register(ParticipantIdentity)
class ParticipantIdentityAdmin(admin.ModelAdmin):
    list_display = ('participant', 'first_name', 'last_name', 'contact_phone', 'created_at')
    search_fields = ('participant__study_code', 'first_name', 'last_name', 'contact_phone')
    readonly_fields = ('created_at',)

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.is_super_admin

    def has_view_permission(self, request, obj=None):
        return request.user.is_authenticated and request.user.is_super_admin

    def has_change_permission(self, request, obj=None):
        return request.user.is_authenticated and request.user.is_super_admin

    def has_delete_permission(self, request, obj=None):
        return request.user.is_authenticated and request.user.is_super_admin

