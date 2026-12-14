# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from stock.models import StockMovement

from .models import Category, Product

# Test-only values, defined once.
PASSWORD = "S3cure-pass!"


class BaseCase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PASSWORD)
        self.staff = User.objects.create_user("sam", password=PASSWORD)
        self.cat = Category.objects.create(name="Stationery")

    def login_admin(self):
        self.client.login(username="boss", password=PASSWORD)

    def login_staff(self):
        self.client.login(username="sam", password=PASSWORD)


class CategoryTests(BaseCase):  # US-07
    def test_add_rename_delete(self):
        self.login_admin()
        self.client.post(reverse("products:category_list"), {"name": "Drinks"})
        drinks = Category.objects.get(name="Drinks")
        self.client.post(
            reverse("products:category_rename", args=[drinks.pk]), {"name": "Beverages"}
        )
        drinks.refresh_from_db()
        self.assertEqual(drinks.name, "Beverages")
        self.client.post(reverse("products:category_delete", args=[drinks.pk]))
        self.assertFalse(Category.objects.filter(pk=drinks.pk).exists())

    def test_duplicate_name_rejected(self):
        self.login_admin()
        r = self.client.post(reverse("products:category_list"), {"name": "Stationery"})
        self.assertContains(r, "already exists")

    def test_category_with_products_cannot_be_deleted(self):
        self.login_admin()
        Product.objects.create(name="Pen", category=self.cat, price="1.00", quantity=1)
        r = self.client.post(reverse("products:category_delete", args=[self.cat.pk]), follow=True)
        self.assertTrue(Category.objects.filter(pk=self.cat.pk).exists())
        self.assertContains(r, "cannot be deleted")


class AddProductTests(BaseCase):  # US-08
    url = "products:product_create"

    def post(self, **kw):
        d = {
            "name": "Notebook",
            "category": self.cat.pk,
            "price": "3.99",
            "quantity": "10",
            "min_stock": "4",
        }
        d.update(kw)
        return self.client.post(reverse(self.url), d)

    def test_product_saved_with_opening_stock_entry(self):
        self.login_admin()
        self.post()
        p = Product.objects.get(name="Notebook")
        self.assertEqual((p.quantity, p.min_stock), (10, 4))
        m = StockMovement.objects.get(product=p)
        self.assertEqual(
            (m.movement_type, m.amount, m.quantity_after, m.user),
            (StockMovement.OPENING, 10, 10, self.admin),
        )

    def test_invalid_input_rejected(self):
        self.login_admin()
        for bad in (
            {"name": "  "},
            {"price": "-1"},
            {"quantity": "-5"},
            {"price": "abc"},
            {"min_stock": "-1"},
        ):
            r = self.post(**bad)
            self.assertEqual(r.status_code, 200, bad)
        self.assertEqual(Product.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_requires_a_category(self):
        self.login_admin()
        Category.objects.all().delete()
        r = self.client.get(reverse(self.url), follow=True)
        self.assertContains(r, "Add at least one category")

    def test_staff_cannot_add(self):
        self.login_staff()
        self.assertEqual(self.post().status_code, 403)
        self.assertEqual(Product.objects.count(), 0)


class ProductListAndEditTests(BaseCase):  # US-09, US-11, US-15
    def setUp(self):
        super().setUp()
        self.p = Product.objects.create(
            name="Pen", category=self.cat, price="1.25", quantity=12, min_stock=5
        )

    def test_list_shows_products_to_any_user(self):
        self.login_staff()
        r = self.client.get(reverse("products:product_list"))
        self.assertContains(r, "Pen")
        self.assertContains(r, "Stationery")
        self.assertNotContains(r, "Add product")  # admin-only button hidden

    def test_empty_list_message(self):
        Product.objects.all().delete()
        self.login_staff()
        self.assertContains(
            self.client.get(reverse("products:product_list")), "There are no products yet"
        )

    def test_edit_changes_details_but_never_quantity(self):
        self.login_admin()
        self.client.post(
            reverse("products:product_edit", args=[self.p.pk]),
            {
                "name": "Pen Blue",
                "category": self.cat.pk,
                "price": "1.50",
                "min_stock": "8",
                "quantity": "999",
            },
        )
        self.p.refresh_from_db()
        self.assertEqual(
            (self.p.name, str(self.p.price), self.p.min_stock), ("Pen Blue", "1.50", 8)
        )
        self.assertEqual(self.p.quantity, 12)

    def test_minimum_level_must_be_whole_number_zero_or_more(self):
        self.login_admin()
        for bad in ("-1", "2.5", "abc"):
            self.client.post(
                reverse("products:product_edit", args=[self.p.pk]),
                {"name": "Pen", "category": self.cat.pk, "price": "1.25", "min_stock": bad},
            )
            self.p.refresh_from_db()
            self.assertEqual(self.p.min_stock, 5, bad)

    def test_new_minimum_level_used_straight_away(self):
        self.login_admin()
        self.assertNotIn(self.p, Product.objects.low_stock())
        self.client.post(
            reverse("products:product_edit", args=[self.p.pk]),
            {"name": "Pen", "category": self.cat.pk, "price": "1.25", "min_stock": "20"},
        )
        self.assertIn(self.p, Product.objects.low_stock())


class ExtraValidationTests(BaseCase):
    def test_category_names_are_unique_ignoring_case(self):
        self.login_admin()
        r = self.client.post(reverse("products:category_list"), {"name": "stationery"})
        self.assertContains(r, "already exists")
        self.assertEqual(Category.objects.count(), 1)

    def test_renaming_a_category_to_its_own_name_still_works(self):
        self.login_admin()
        self.client.post(
            reverse("products:category_rename", args=[self.cat.pk]), {"name": "STATIONERY"}
        )
        self.cat.refresh_from_db()
        self.assertEqual(self.cat.name, "STATIONERY")

    def test_absurd_starting_quantity_is_rejected(self):
        self.login_admin()
        r = self.client.post(
            reverse("products:product_create"),
            {
                "name": "X",
                "category": self.cat.pk,
                "price": "1",
                "quantity": "3000000000",
                "min_stock": "0",
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Product.objects.count(), 0)
