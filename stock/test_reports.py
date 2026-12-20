# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 3
"""Tests for US-19 (product history) and US-25 to US-28 (movement report and CSV export)."""

import csv
import io

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from products.models import Category, Product

from .models import StockMovement
from .services import record_movement, record_opening_stock

# Test-only values, defined once.
PASSWORD = "S3cure-pass!"


class ReportBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PASSWORD)
        self.staff = User.objects.create_user("sam", password=PASSWORD)
        self.drinks = Category.objects.create(name="Drinks")
        self.pens = Category.objects.create(name="Stationery")
        self.water = Product.objects.create(
            name="Water", category=self.drinks, price="1.50", quantity=10, min_stock=2
        )
        self.pen = Product.objects.create(
            name="Pen", category=self.pens, price="1.00", quantity=5, min_stock=2
        )
        for product in (self.water, self.pen):
            record_opening_stock(product, self.admin)
        record_movement(self.water, self.staff, StockMovement.IN, 5)
        record_movement(self.water, self.staff, StockMovement.OUT, 3)
        record_movement(self.pen, self.staff, StockMovement.OUT, 1)

    def login(self, username="boss"):
        self.client.login(username=username, password=PASSWORD)


class ProductHistoryTests(ReportBase):  # US-19
    def test_history_is_newest_first_with_all_columns(self):
        self.login("sam")
        r = self.client.get(reverse("stock:product_history", args=[self.water.pk]))
        movements = list(r.context["movements"])
        self.assertEqual([m.movement_type for m in movements], ["out", "in", "opening"])
        self.assertContains(r, "Stock Out")
        self.assertContains(r, "Quantity after")
        self.assertContains(r, "sam")

    def test_history_page_changes_nothing(self):
        self.login("sam")
        before = StockMovement.objects.count()
        self.client.get(reverse("stock:product_history", args=[self.water.pk]))
        self.assertEqual(StockMovement.objects.count(), before)

    def test_login_required_and_unknown_product(self):
        url = reverse("stock:product_history", args=[self.water.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.login("sam")
        self.assertEqual(
            self.client.get(reverse("stock:product_history", args=[9999])).status_code, 404
        )


class ReportTests(ReportBase):  # US-25, US-27
    def test_admin_sees_all_movements_newest_first(self):
        self.login()
        r = self.client.get(reverse("stock:report"))
        self.assertEqual(r.context["count"], 5)
        rows = list(r.context["page"].object_list)
        self.assertEqual(rows, sorted(rows, key=lambda m: (m.created_at, m.pk), reverse=True))
        self.assertContains(r, "Units added by Stock In: <strong>5</strong>")
        self.assertContains(r, "Units removed by Stock Out: <strong>4</strong>")

    def test_staff_cannot_open_report_or_export(self):
        self.login("sam")
        self.assertEqual(self.client.get(reverse("stock:report")).status_code, 403)
        self.assertEqual(self.client.get(reverse("stock:report_export")).status_code, 403)

    def test_anonymous_goes_to_login(self):
        self.assertEqual(self.client.get(reverse("stock:report")).status_code, 302)

    def test_category_filter(self):
        self.login()
        r = self.client.get(reverse("stock:report"), {"category": self.pens.pk})
        self.assertEqual({m.product.name for m in r.context["page"].object_list}, {"Pen"})

    def test_deleted_product_stays_in_the_report(self):
        self.pen.is_active = False
        self.pen.save()
        self.login()
        r = self.client.get(reverse("stock:report"))
        self.assertEqual(r.context["count"], 5)
        self.assertContains(r, "(deleted)")

    def test_report_changes_nothing(self):
        self.login()
        self.client.get(reverse("stock:report"), {"category": self.pens.pk})
        self.assertEqual(StockMovement.objects.count(), 5)


class DateFilterTests(ReportBase):  # US-26
    def test_range_with_only_today_keeps_everything(self):
        self.login()
        today = timezone.localdate().isoformat()
        r = self.client.get(reverse("stock:report"), {"date_from": today, "date_to": today})
        self.assertEqual(r.context["count"], 5)

    def test_range_in_the_past_shows_nothing(self):
        self.login()
        r = self.client.get(
            reverse("stock:report"), {"date_from": "2020-01-01", "date_to": "2020-01-31"}
        )
        self.assertEqual(r.context["count"], 0)
        self.assertContains(r, "No movements match these filters.")

    def test_start_after_end_shows_error_and_no_rows(self):
        self.login()
        r = self.client.get(
            reverse("stock:report"), {"date_from": "2026-02-01", "date_to": "2026-01-01"}
        )
        self.assertContains(r, "The start date cannot be after the end date.")
        self.assertIsNone(r.context["page"])

    def test_bad_date_text_shows_error(self):
        self.login()
        r = self.client.get(reverse("stock:report"), {"date_from": "yesterday"})
        self.assertContains(r, "Enter the start date as YYYY-MM-DD.")

    def test_date_and_category_work_together(self):
        self.login()
        today = timezone.localdate().isoformat()
        r = self.client.get(
            reverse("stock:report"),
            {"date_from": today, "date_to": today, "category": self.drinks.pk},
        )
        self.assertEqual(r.context["count"], 3)
        r = self.client.get(
            reverse("stock:report"),
            {"date_from": "2020-01-01", "date_to": "2020-01-02", "category": self.drinks.pk},
        )
        self.assertEqual(r.context["count"], 0)


class ExportTests(ReportBase):  # US-28
    def read(self, params=None):
        r = self.client.get(reverse("stock:report_export"), params or {})
        rows = list(csv.reader(io.StringIO(r.content.decode())))
        return r, rows

    def test_csv_has_header_and_every_row(self):
        self.login()
        r, rows = self.read()
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertEqual(rows[0][:3], ["Date", "Product", "Category"])
        self.assertEqual(len(rows) - 1, 5)

    def test_csv_uses_the_same_filters_as_the_report(self):
        self.login()
        _, rows = self.read({"category": self.pens.pk})
        self.assertEqual({row[1] for row in rows[1:]}, {"Pen"})

    def test_invalid_filters_do_not_download(self):
        self.login()
        r = self.client.get(
            reverse("stock:report_export"), {"date_from": "2026-02-01", "date_to": "2026-01-01"}
        )
        self.assertEqual(r.status_code, 302)

    def test_formula_like_names_are_neutralised(self):
        evil = Product.objects.create(
            name="=SUM(A1)", category=self.pens, price="1", quantity=1, min_stock=0
        )
        record_opening_stock(evil, self.admin)
        self.login()
        _, rows = self.read()
        self.assertIn("'=SUM(A1)", {row[1] for row in rows[1:]})

    def test_export_changes_nothing(self):
        self.login()
        self.read()
        self.assertEqual(StockMovement.objects.count(), 5)
