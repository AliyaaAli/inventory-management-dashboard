# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.conf import settings
from django.db import models


class ImmutableQuerySet(models.QuerySet):
    """US-18 / NFR-07: history rows can be added but never changed or removed."""

    def update(self, **kwargs):
        raise PermissionError("Stock history cannot be edited.")

    def delete(self):
        raise PermissionError("Stock history cannot be deleted.")


class StockMovement(models.Model):
    IN = "in"
    OUT = "out"
    OPENING = "opening"
    TYPE_CHOICES = [(IN, "Stock In"), (OUT, "Stock Out"), (OPENING, "Opening stock")]

    product = models.ForeignKey(
        "products.Product", on_delete=models.PROTECT, related_name="movements"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="movements"
    )
    movement_type = models.CharField("type", max_length=10, choices=TYPE_CHOICES)
    amount = models.PositiveIntegerField()
    quantity_after = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ImmutableQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.get_movement_type_display()} {self.amount} x {self.product}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionError("Stock history cannot be edited.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Stock history cannot be deleted.")
