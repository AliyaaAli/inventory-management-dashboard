# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 3
from django.urls import path

from . import reports, views
from .models import StockMovement

app_name = "stock"

urlpatterns = [
    path("low/", views.LowStockListView.as_view(), name="low_stock"),
    path("report/", reports.MovementReportView.as_view(), name="report"),
    path("report/export/", reports.MovementReportExportView.as_view(), name="report_export"),
    path("<int:pk>/history/", reports.ProductHistoryView.as_view(), name="product_history"),
    path(
        "<int:pk>/in/",
        views.StockChangeView.as_view(movement_type=StockMovement.IN),
        name="stock_in",
    ),
    path(
        "<int:pk>/out/",
        views.StockChangeView.as_view(movement_type=StockMovement.OUT),
        name="stock_out",
    ),
]
