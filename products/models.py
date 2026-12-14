# Author: Yaroslav Rudskyi (N01683204)
# Team: Scrumventory | CPAN 359 | Sprint 2
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def low_stock(self):
        """Low stock = quantity is less than the minimum level (US-20)."""
        return self.active().filter(quantity__lt=F("min_stock"))


class Product(models.Model):
    name = models.CharField(max_length=120)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    quantity = models.PositiveIntegerField(default=0)
    min_stock = models.PositiveIntegerField("minimum level", default=0)
    is_active = models.BooleanField(default=True)  # used by Delete product (US-12, Sprint 3)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_low(self):
        return self.quantity < self.min_stock
