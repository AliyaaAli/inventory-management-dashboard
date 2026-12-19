# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 3
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.views.generic import TemplateView

from products.models import Product
from stock.models import StockMovement

LOW_STOCK_PREVIEW = 5  # how many low-stock products the dashboard lists (US-23)
RECENT_ACTIVITY = 10  # how many recent changes the dashboard lists (US-24)


class DashboardView(LoginRequiredMixin, TemplateView):
    """Landing page: totals (US-22), low-stock widget (US-23), recent activity (US-24)."""

    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        products = Product.objects.active()  # deleted products are never counted
        value = ExpressionWrapper(
            F("price") * F("quantity"), output_field=DecimalField(max_digits=20, decimal_places=2)
        )
        low = products.low_stock()
        ctx["product_count"] = products.count()
        ctx["stock_value"] = products.aggregate(total=Sum(value))["total"] or Decimal("0")
        ctx["low_count"] = low.count()
        ctx["low_products"] = low.select_related("category")[:LOW_STOCK_PREVIEW]
        ctx["recent"] = StockMovement.objects.select_related("product", "user")[:RECENT_ACTIVITY]
        return ctx
