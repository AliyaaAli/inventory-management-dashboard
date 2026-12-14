# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from unittest import mock

from accounts.models import User
from products.models import Category, Product

from .models import StockMovement
from .services import StockError, record_movement

# Test-only values, defined once.
PASSWORD = "S3cure-pass!"


class StockBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PASSWORD)
        self.staff = User.objects.create_user("sam", password=PASSWORD)
        cat = Category.objects.create(name="Drinks")
        self.p = Product.objects.create(
            name="Water", category=cat, price="1.50", quantity=10, min_stock=5
        )

    def login_staff(self):
        self.client.login(username="sam", password=PASSWORD)


class StockInTests(StockBase):  # US-16
    def test_stock_in_increases_quantity_and_logs(self):
        self.login_staff()
        r = self.client.post(
            reverse("stock:stock_in", args=[self.p.pk]), {"amount": "7"}, follow=True
        )
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 17)
        m = StockMovement.objects.get()
        self.assertEqual(
            (m.movement_type, m.amount, m.quantity_after, m.user),
            (StockMovement.IN, 7, 17, self.staff),
        )
        self.assertContains(r, "now 17 in stock")

    def test_zero_negative_and_text_rejected(self):
        self.login_staff()
        for bad in ("0", "-3", "abc", ""):
            r = self.client.post(reverse("stock:stock_in", args=[self.p.pk]), {"amount": bad})
            self.assertEqual(r.status_code, 200, bad)
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 10)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_login_required(self):
        r = self.client.post(reverse("stock:stock_in", args=[self.p.pk]), {"amount": "1"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(StockMovement.objects.count(), 0)


class StockOutTests(StockBase):  # US-17
    def test_stock_out_decreases_quantity_and_logs(self):
        self.login_staff()
        self.client.post(reverse("stock:stock_out", args=[self.p.pk]), {"amount": "4"})
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 6)
        m = StockMovement.objects.get()
        self.assertEqual((m.movement_type, m.amount, m.quantity_after), (StockMovement.OUT, 4, 6))

    def test_removing_exactly_what_is_in_stock_is_allowed(self):
        self.login_staff()
        self.client.post(reverse("stock:stock_out", args=[self.p.pk]), {"amount": "10"})
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 0)

    def test_more_than_in_stock_is_rejected_and_nothing_changes(self):
        self.login_staff()
        r = self.client.post(reverse("stock:stock_out", args=[self.p.pk]), {"amount": "11"})
        self.assertContains(r, "Not enough stock")
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 10)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_zero_and_negative_amounts_rejected(self):
        self.login_staff()
        for bad in ("0", "-2"):
            r = self.client.post(reverse("stock:stock_out", args=[self.p.pk]), {"amount": bad})
            self.assertContains(r, "Enter an amount of 1 or more")
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 10)

    def test_quantity_never_negative_over_a_series_of_changes(self):
        for amount in (3, 3, 3, 3, 3):
            try:
                record_movement(self.p, self.staff, StockMovement.OUT, amount)
            except StockError:
                pass
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 1)
        self.assertGreaterEqual(self.p.quantity, 0)


class HistoryLogTests(StockBase):  # US-18, NFR-06, NFR-07
    def test_one_entry_per_change_with_running_quantity(self):
        record_movement(self.p, self.staff, StockMovement.IN, 5)
        record_movement(self.p, self.admin, StockMovement.OUT, 2)
        rows = list(
            StockMovement.objects.order_by("id").values_list(
                "movement_type", "amount", "quantity_after", "user__username"
            )
        )
        self.assertEqual(rows, [("in", 5, 15, "sam"), ("out", 2, 13, "boss")])

    def test_entries_cannot_be_edited_or_deleted(self):
        m = record_movement(self.p, self.staff, StockMovement.IN, 5)
        m.amount = 99
        with self.assertRaises(PermissionError):
            m.save()
        with self.assertRaises(PermissionError):
            m.delete()
        with self.assertRaises(PermissionError):
            StockMovement.objects.all().update(amount=1)
        with self.assertRaises(PermissionError):
            StockMovement.objects.all().delete()
        self.assertEqual(StockMovement.objects.get().amount, 5)

    def test_admin_site_is_read_only(self):
        record_movement(self.p, self.staff, StockMovement.IN, 5)
        self.client.login(username="boss", password=PASSWORD)
        m = StockMovement.objects.get()
        self.assertEqual(
            self.client.get(reverse("admin:stock_stockmovement_changelist")).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("admin:stock_stockmovement_add")).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:stock_stockmovement_delete", args=[m.pk]), {"post": "yes"}
            ).status_code,
            403,
        )

    def test_quantity_change_and_history_entry_are_saved_together(self):
        """If the history entry cannot be saved, the quantity change is rolled back (NFR-06)."""
        with mock.patch(
            "stock.services.StockMovement.objects.create", side_effect=IntegrityError("boom")
        ):
            with self.assertRaises(IntegrityError):
                record_movement(self.p, self.staff, StockMovement.IN, 5)
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 10)
        self.assertEqual(StockMovement.objects.count(), 0)


class LowStockListTests(StockBase):  # US-20
    def test_lists_only_products_below_minimum(self):
        cat = self.p.category
        Product.objects.create(name="Juice", category=cat, price="4", quantity=2, min_stock=10)
        Product.objects.create(
            name="Exactly", category=cat, price="4", quantity=5, min_stock=5
        )  # equal is NOT low
        self.login_staff()
        r = self.client.get(reverse("stock:low_stock"))
        self.assertContains(r, "Juice")
        self.assertNotContains(r, "Exactly")
        self.assertNotContains(r, "Water")

    def test_updates_after_stock_changes_and_empty_message(self):
        self.login_staff()
        self.assertContains(
            self.client.get(reverse("stock:low_stock")), "No products are low on stock"
        )
        record_movement(self.p, self.staff, StockMovement.OUT, 6)  # 10 -> 4, below 5
        self.assertContains(self.client.get(reverse("stock:low_stock")), "Water")
        record_movement(self.p, self.staff, StockMovement.IN, 10)  # 14, restocked
        self.assertContains(
            self.client.get(reverse("stock:low_stock")), "No products are low on stock"
        )

    def test_login_required(self):
        self.assertEqual(self.client.get(reverse("stock:low_stock")).status_code, 302)


class LimitTests(StockBase):  # extreme input must be rejected, never crash
    def test_huge_amount_is_rejected_not_a_server_error(self):
        self.login_staff()
        for huge in ("99999999999999999999", "1000001"):
            r = self.client.post(reverse("stock:stock_in", args=[self.p.pk]), {"amount": huge})
            self.assertContains(r, "or less")
        self.p.refresh_from_db()
        self.assertEqual(self.p.quantity, 10)

    def test_total_quantity_limit(self):
        from .services import MAX_QUANTITY

        Product.objects.filter(pk=self.p.pk).update(quantity=MAX_QUANTITY)
        with self.assertRaises(StockError):
            record_movement(self.p, self.staff, StockMovement.IN, 1)
