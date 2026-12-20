# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 3
"""Product stock history (US-19) and the Admin movement report (US-25 to US-28)."""

import csv

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.generic import ListView, TemplateView

from accounts.mixins import AdminRequiredMixin
from products.models import Product

from .forms import ReportFilterForm
from .models import StockMovement

HISTORY_PAGE_SIZE = 20
REPORT_PAGE_SIZE = 50
CSV_FILENAME = "stock-movements.csv"
CSV_HEADER = ["Date", "Product", "Category", "Type", "Amount", "Quantity after", "User"]


class ProductHistoryView(LoginRequiredMixin, ListView):
    """US-19: the history of one product, newest first. Nothing is changed here."""

    template_name = "stock/product_history.html"
    context_object_name = "movements"
    paginate_by = HISTORY_PAGE_SIZE

    def get_product(self):
        return get_object_or_404(Product.objects.active(), pk=self.kwargs["pk"])

    def get_queryset(self):
        return self.get_product().movements.select_related("user")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["product"] = self.get_product()
        return ctx


def filtered_movements(form):
    """The report rows for a valid filter form (US-25 to US-27). Newest first."""
    movements = StockMovement.objects.select_related("product__category", "user")
    data = form.cleaned_data
    if data.get("date_from"):
        movements = movements.filter(created_at__date__gte=data["date_from"])
    if data.get("date_to"):
        movements = movements.filter(created_at__date__lte=data["date_to"])
    if data.get("category"):
        movements = movements.filter(product__category=data["category"])
    return movements


def safe_cell(value):
    """Stop spreadsheet programs from running a cell that starts like a formula."""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


class MovementReportView(AdminRequiredMixin, TemplateView):
    """US-25 report with the date range (US-26) and category (US-27) filters."""

    template_name = "stock/movement_report.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = ReportFilterForm(self.request.GET)  # bound even with no filters: all optional
        ctx["form"] = form
        ctx["page"] = None
        ctx["show_report"] = False
        ctx["total_in"] = ctx["total_out"] = 0
        if form.is_valid():
            movements = filtered_movements(form)
            paginator = Paginator(movements, REPORT_PAGE_SIZE)
            ctx["show_report"] = True
            ctx["page"] = paginator.get_page(self.request.GET.get("page"))
            ctx["count"] = paginator.count
            sums = movements.values("movement_type").annotate(total=Sum("amount"))
            totals = {row["movement_type"]: row["total"] for row in sums}
            ctx["total_in"] = totals.get(StockMovement.IN, 0)
            ctx["total_out"] = totals.get(StockMovement.OUT, 0)
            query = self.request.GET.copy()
            query.pop("page", None)
            ctx["querystring"] = query.urlencode()
        return ctx


class MovementReportExportView(AdminRequiredMixin, TemplateView):
    """US-28: download the rows the report currently shows (same filters) as a CSV file."""

    def get(self, request, *args, **kwargs):
        form = ReportFilterForm(request.GET)
        if not form.is_valid():
            messages.error(request, "Fix the filters before exporting the report.")
            return redirect("stock:report")
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{CSV_FILENAME}"'
        writer = csv.writer(response)
        writer.writerow(CSV_HEADER)
        for m in filtered_movements(form):
            writer.writerow(
                [
                    timezone.localtime(m.created_at).strftime("%Y-%m-%d %H:%M"),
                    safe_cell(m.product.name),
                    safe_cell(m.product.category.name),
                    m.get_movement_type_display(),
                    m.amount,
                    m.quantity_after,
                    safe_cell(m.user.username),
                ]
            )
        return response
