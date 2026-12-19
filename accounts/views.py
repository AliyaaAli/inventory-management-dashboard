# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 3
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from .forms import StaffCreateForm, StaffEditForm
from .mixins import AdminRequiredMixin
from .models import User


class StaffListView(AdminRequiredMixin, ListView):
    model = User
    template_name = "accounts/staff_list.html"
    context_object_name = "users"

    def get_queryset(self):
        return User.objects.order_by("role", "username")


class StaffCreateView(AdminRequiredMixin, CreateView):
    form_class = StaffCreateForm
    template_name = "accounts/staff_form.html"
    success_url = reverse_lazy("accounts:staff_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Staff account '{self.object.username}' was created.")
        return response


class StaffEditView(AdminRequiredMixin, UpdateView):
    """US-05: edit a Staff account (Admin accounts are not edited here)."""

    form_class = StaffEditForm
    template_name = "accounts/staff_form.html"
    success_url = reverse_lazy("accounts:staff_list")
    extra_context = {"title": "Edit staff account", "button": "Save changes"}

    def get_queryset(self):
        return User.objects.filter(role=User.STAFF)

    def form_valid(self, form):
        messages.success(self.request, f"Staff account '{form.instance.username}' was updated.")
        return super().form_valid(form)


class StaffActiveView(AdminRequiredMixin, TemplateView):
    """US-05 (deactivate) and US-30 (reactivate). The user's past history is never touched."""

    template_name = "accounts/staff_confirm_active.html"
    make_active = False

    def get_target(self):
        return get_object_or_404(User, pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["target"] = self.get_target()
        ctx["make_active"] = self.make_active
        return ctx

    def post(self, request, *args, **kwargs):
        target = self.get_target()
        if target.pk == request.user.pk:
            messages.error(request, "You cannot deactivate your own account.")
        elif target.is_shop_admin:
            messages.error(request, "Admin accounts cannot be changed from this page.")
        else:
            target.is_active = self.make_active
            target.save(update_fields=["is_active"])
            state = "reactivated" if self.make_active else "deactivated"
            messages.success(request, f"Account '{target.username}' was {state}.")
        return redirect("accounts:staff_list")


class PasswordChangeOwnView(LoginRequiredMixin, PasswordChangeView):
    """US-06: any user changes their own password (the current password is required)."""

    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("dashboard")

    def form_valid(self, form):
        messages.success(self.request, "Your password was changed.")
        return super().form_valid(form)
