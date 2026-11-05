from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from apps.accounts.permissions import SupervisorOrAboveMixin
from .models import AuditLog

class AuditLogListView(SupervisorOrAboveMixin, ListView):
    model = AuditLog
    template_name = 'audit/log_list.html'
    context_object_name = 'logs'
    paginate_by = 50

    def get_queryset(self):
        qs = AuditLog.objects.select_related('user').order_by('-timestamp')
        action = self.request.GET.get('action')
        if action:
            qs = qs.filter(action=action)
        model = self.request.GET.get('model')
        if model:
            qs = qs.filter(model_name__icontains=model)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['total_count'] = AuditLog.objects.count()
        ctx['selected_action'] = self.request.GET.get('action', '')
        ctx['selected_model'] = self.request.GET.get('model', '')
        return ctx

