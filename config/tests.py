# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 3
"""Tests for the dashboard: totals (US-22), low-stock widget (US-23), recent activity (US-24)."""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from products.models import Category, Product
from stock.models import StockMovement
from stock.services import record_movement, record_opening_stock

# Test-only values, defined once.
PASSWORD = "S3cure-pass!"


class DashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PASSWORD)
        self.staff = User.objects.create_user("sam", password=PASSWORD)
        self.category = Category.objects.create(name="Drinks")

    def make(self, name, price, quantity, minimum):
        product = Product.objects.create(
            name=name, category=self.category, price=price, quantity=quantity, min_stock=minimum
        )
        record_opening_stock(product, self.admin)
        return product

    def get(self):
        self.client.login(username="sam", password=PASSWORD)
        return self.client.get(reverse("dashboard"))

    def test_empty_system_shows_zeros_and_messages(self):
        r = self.get()
        self.assertEqual((r.context["product_count"], r.context["stock_value"]), (0, 0))
        self.assertEqual(r.context["low_count"], 0)
        self.assertContains(r, "Nothing is low on stock.")
        self.assertContains(r, "No stock changes have been recorded yet.")

    def test_totals_count_value_as_price_times_quantity(self):
        self.make("Water", "1.50", 10, 0)  # 15.00
        self.make("Juice", "4.25", 4, 0)  # 17.00
        r = self.get()
        self.assertEqual(r.context["product_count"], 2)
        self.assertEqual(r.context["stock_value"], Decimal("32.00"))
        self.assertContains(r, "$32.00")

    def test_totals_update_after_stock_change_and_ignore_deleted_products(self):
        water = self.make("Water", "1.50", 10, 0)
        gone = self.make("Old", "100.00", 5, 0)
        gone.is_active = False
        gone.save()
        record_movement(water, self.staff, StockMovement.OUT, 4)
        r = self.get()
        self.assertEqual(r.context["product_count"], 1)
        self.assertEqual(r.context["stock_value"], Decimal("9.00"))

    def test_low_stock_widget_lists_products_with_links(self):
        low = self.make("Juice", "4.00", 2, 10)
        self.make("Water", "1.00", 50, 10)
        r = self.get()
        self.assertEqual(r.context["low_count"], 1)
        self.assertContains(r, reverse("products:product_detail", args=[low.pk]))

    def test_low_stock_preview_is_short_but_count_is_full(self):
        for i in range(7):
            self.make(f"Item {i}", "1.00", 0, 5)
        r = self.get()
        self.assertEqual(r.context["low_count"], 7)
        self.assertEqual(len(r.context["low_products"]), 5)
        self.assertContains(r, "See all 7 low-stock products")

    def test_recent_activity_shows_last_ten_newest_first(self):
        water = self.make("Water", "1.00", 0, 0)  # opening entry
        for _ in range(12):
            record_movement(water, self.staff, StockMovement.IN, 1)
        r = self.get()
        recent = list(r.context["recent"])
        self.assertEqual(len(recent), 10)
        self.assertEqual(recent[0].quantity_after, 12)

    def test_login_required(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_admin_only_tiles_are_hidden_from_staff(self):
        r = self.get()
        self.assertNotContains(r, "Movement report")
        self.client.logout()
        self.client.login(username="boss", password=PASSWORD)
        self.assertContains(self.client.get(reverse("dashboard")), "Movement report")
