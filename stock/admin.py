# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib import admin

from .models import StockMovement


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    """Read-only view of the history log (US-18). Screens for it come in Sprint 3."""

    list_display = ("created_at", "product", "movement_type", "amount", "quantity_after", "user")
    list_filter = ("movement_type",)
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
