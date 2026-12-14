# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.urls import path

from . import views
from .models import StockMovement

app_name = "stock"

urlpatterns = [
    path("low/", views.LowStockListView.as_view(), name="low_stock"),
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
