# Author: Yaroslav Rudskyi (N01683204)
# Team: Scrumventory | CPAN 359 | Sprint 3
"""Tests for US-10 (details), US-12 (delete), US-13 (search), US-14 (filter), US-21 (Low)."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from stock.models import StockMovement
from stock.services import record_movement, record_opening_stock

from .models import Category, Product

# Test-only values, defined once.
PASSWORD = "S3cure-pass!"


class BrowseBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PASSWORD)
        self.staff = User.objects.create_user("sam", password=PASSWORD)
        self.pens = Category.objects.create(name="Stationery")
        self.drinks = Category.objects.create(name="Drinks")
        self.pen = self.make("Blue Pen", self.pens, "1.25", 30, 10)
        self.water = self.make("Water 500ml", self.drinks, "1.50", 3, 10)  # low
        self.juice = self.make("Orange Juice", self.drinks, "4.00", 20, 5)

    def make(self, name, category, price, quantity, minimum):
        product = Product.objects.create(
            name=name, category=category, price=price, quantity=quantity, min_stock=minimum
        )
        record_opening_stock(product, self.admin)
        return product

    def login(self, username):
        self.client.login(username=username, password=PASSWORD)


class SearchTests(BrowseBase):  # US-13
    def test_search_is_case_insensitive_and_matches_part_of_name(self):
        self.login("sam")
        r = self.client.get(reverse("products:product_list"), {"q": "pen"})
        self.assertContains(r, "Blue Pen")
        self.assertNotContains(r, "Orange Juice")

    def test_no_match_shows_message(self):
        self.login("sam")
        r = self.client.get(reverse("products:product_list"), {"q": "zzz"})
        self.assertContains(r, "No products match your search")

    def test_clearing_search_shows_everything(self):
        self.login("sam")
        r = self.client.get(reverse("products:product_list"), {"q": "", "category": ""})
        self.assertEqual(len(r.context["products"]), 3)
        self.assertFalse(r.context["is_filtered"])

    def test_wildcard_characters_are_plain_text(self):
        self.login("sam")
        r = self.client.get(reverse("products:product_list"), {"q": "%"})
        self.assertEqual(len(r.context["products"]), 0)

    def test_login_required(self):
        r = self.client.get(reverse("products:product_list"), {"q": "pen"})
        self.assertEqual(r.status_code, 302)


class FilterTests(BrowseBase):  # US-14
    def test_filter_by_category(self):
        self.login("sam")
        r = self.client.get(reverse("products:product_list"), {"category": self.drinks.pk})
        self.assertEqual({p.name for p in r.context["products"]}, {"Water 500ml", "Orange Juice"})

    def test_search_and_filter_work_together(self):
        self.login("sam")
        r = self.client.get(
            reverse("products:product_list"), {"q": "water", "category": self.drinks.pk}
        )
        self.assertEqual([p.name for p in r.context["products"]], ["Water 500ml"])

    def test_unknown_category_shows_error_and_all_products(self):
        self.login("sam")
        r = self.client.get(reverse("products:product_list"), {"category": "9999"})
        self.assertContains(r, "Choose a category from the list.")
        self.assertEqual(len(r.context["products"]), 3)


class LowLabelTests(BrowseBase):  # US-21
    def test_low_product_has_text_label_and_goes_away_after_restock(self):
        self.login("sam")
        url = reverse("products:product_list")
        r = self.client.get(url)
        self.assertEqual(r.content.decode().count('<span class="badge">Low</span>'), 1)
        record_movement(self.water, self.staff, StockMovement.IN, 20)
        r = self.client.get(url)
        self.assertNotContains(r, '<span class="badge">Low</span>')


class DetailTests(BrowseBase):  # US-10
    def test_details_show_all_fields_and_change_nothing(self):
        self.login("sam")
        r = self.client.get(reverse("products:product_detail", args=[self.water.pk]))
        for text in ("Water 500ml", "Drinks", "1.50", "3", "10"):
            self.assertContains(r, text)
        self.assertNotContains(r, "Delete")  # Staff cannot see Admin buttons
        self.water.refresh_from_db()
        self.assertEqual(self.water.quantity, 3)

    def test_admin_sees_edit_and_delete(self):
        self.login("boss")
        r = self.client.get(reverse("products:product_detail", args=[self.water.pk]))
        self.assertContains(r, "Delete")

    def test_missing_product_is_404(self):
        self.login("sam")
        self.assertEqual(
            self.client.get(reverse("products:product_detail", args=[9999])).status_code, 404
        )


class DeleteTests(BrowseBase):  # US-12
    def test_admin_deletes_after_confirmation_and_history_is_kept(self):
        self.login("boss")
        url = reverse("products:product_delete", args=[self.pen.pk])
        self.assertContains(self.client.get(url), "Yes, delete")
        self.client.post(url)
        self.pen.refresh_from_db()
        self.assertFalse(self.pen.is_active)
        self.assertEqual(StockMovement.objects.filter(product=self.pen).count(), 1)
        listed = self.client.get(reverse("products:product_list")).context["products"]
        self.assertNotIn(self.pen, listed)
        self.assertNotIn(self.pen, self.client.get(reverse("stock:low_stock")).context["products"])
        self.assertEqual(
            self.client.get(reverse("stock:stock_in", args=[self.pen.pk])).status_code, 404
        )

    def test_staff_cannot_delete(self):
        self.login("sam")
        r = self.client.post(reverse("products:product_delete", args=[self.pen.pk]))
        self.assertEqual(r.status_code, 403)
        self.pen.refresh_from_db()
        self.assertTrue(self.pen.is_active)

    def test_get_does_not_delete(self):
        self.login("boss")
        self.client.get(reverse("products:product_delete", args=[self.pen.pk]))
        self.pen.refresh_from_db()
        self.assertTrue(self.pen.is_active)

    def test_category_with_only_deleted_products_cannot_be_removed(self):
        self.login("boss")
        for product in (self.water, self.juice):
            self.client.post(reverse("products:product_delete", args=[product.pk]))
        r = self.client.post(
            reverse("products:category_delete", args=[self.drinks.pk]), follow=True
        )
        self.assertContains(r, "kept for the stock history")
        self.assertTrue(Category.objects.filter(pk=self.drinks.pk).exists())
