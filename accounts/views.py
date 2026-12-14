# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from .forms import StaffCreateForm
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
