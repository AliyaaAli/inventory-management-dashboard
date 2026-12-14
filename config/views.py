# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView


class DashboardView(LoginRequiredMixin, TemplateView):
    """Landing page after login (US-01). Summary widgets arrive in Sprint 3 (US-22 to US-24)."""

    template_name = "dashboard.html"
