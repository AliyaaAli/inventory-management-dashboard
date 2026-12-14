# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib import admin
from django.urls import include, path

from .views import DashboardView

urlpatterns = [
    path("", DashboardView.as_view(), name="dashboard"),
    path("accounts/", include("accounts.urls")),
    path("products/", include("products.urls")),
    path("stock/", include("stock.urls")),
    path("django-admin/", admin.site.urls),
]
