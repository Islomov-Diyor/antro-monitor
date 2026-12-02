import secrets
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from .models import User
from .forms import LoginForm, UserForm
from .permissions import SuperAdminRequiredMixin

class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True

class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('accounts:login')

class UserListView(SuperAdminRequiredMixin, ListView):
    model = User
    template_name = 'accounts/user_list.html'
    context_object_name = 'users'
    paginate_by = 20

    def get_queryset(self):
        return User.objects.select_related('assigned_region').order_by('-date_joined')

class UserCreateView(SuperAdminRequiredMixin, CreateView):
    model = User
    form_class = UserForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user_list')

    def form_valid(self, form):
        user = form.save(commit=False)
        initial_password = secrets.token_urlsafe(9)  # Random one-time initial password
        user.set_password(initial_password)
        user.save()
        messages.success(self.request, _("Foydalanuvchi muvaffaqiyatli yaratildi. Boshlang'ich parol: %(password)s") % {'password': initial_password})
        return super().form_valid(form)

class UserUpdateView(SuperAdminRequiredMixin, UpdateView):
    model = User
    form_class = UserForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user_list')

    def form_valid(self, form):
        messages.success(self.request, _("Foydalanuvchi ma'lumotlari yangilandi."))
        return super().form_valid(form)

