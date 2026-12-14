# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.test import TestCase
from django.urls import reverse

from products.models import Category

from .models import User

# Test-only values, defined once.
PASSWORD = "S3cure-pass!"
NEW_PASSWORD = "Tr1cky-pass-77"


class LoginLogoutTests(TestCase):  # US-01, US-02
    def setUp(self):
        self.staff = User.objects.create_user("sam", password=PASSWORD, role=User.STAFF)

    def test_login_success_goes_to_dashboard(self):
        r = self.client.post(
            reverse("accounts:login"), {"username": "sam", "password": PASSWORD}, follow=True
        )
        self.assertRedirects(r, reverse("dashboard"))
        self.assertContains(r, "Welcome")

    def test_wrong_password_shows_error_and_stays_on_login(self):
        r = self.client.post(reverse("accounts:login"), {"username": "sam", "password": "wrong"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Please enter a correct username and password")

    def test_deactivated_user_cannot_log_in(self):
        self.staff.is_active = False
        self.staff.save()
        r = self.client.post(reverse("accounts:login"), {"username": "sam", "password": PASSWORD})
        self.assertContains(r, "Please enter a correct username and password")

    def test_protected_page_redirects_to_login(self):
        r = self.client.get(reverse("products:product_list"))
        self.assertRedirects(
            r, f"{reverse('accounts:login')}?next={reverse('products:product_list')}"
        )

    def test_logout_ends_session(self):
        self.client.login(username="sam", password=PASSWORD)
        r = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(r, reverse("accounts:login"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)


class RoleAccessTests(TestCase):  # US-03, NFR-01
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PASSWORD)
        self.staff = User.objects.create_user("sam", password=PASSWORD)
        Category.objects.create(name="Stationery")  # "Add product" needs at least one category
        self.admin_urls = [
            reverse("accounts:staff_list"),
            reverse("accounts:staff_create"),
            reverse("products:category_list"),
            reverse("products:product_create"),
        ]

    def test_superuser_gets_admin_role(self):
        self.assertTrue(self.admin.is_shop_admin)
        self.assertFalse(self.staff.is_shop_admin)

    def test_staff_gets_access_denied_on_admin_pages(self):
        self.client.login(username="sam", password=PASSWORD)
        for url in self.admin_urls:
            self.assertEqual(self.client.get(url).status_code, 403, url)

    def test_staff_cannot_post_to_admin_pages(self):
        self.client.login(username="sam", password=PASSWORD)
        r = self.client.post(
            reverse("accounts:staff_create"),
            {"username": "x", "password1": PASSWORD, "password2": PASSWORD},
        )
        self.assertEqual(r.status_code, 403)
        self.assertFalse(User.objects.filter(username="x").exists())

    def test_admin_can_open_every_admin_page(self):
        self.client.login(username="boss", password=PASSWORD)
        for url in self.admin_urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_admin_menu_items_hidden_from_staff(self):
        self.client.login(username="sam", password=PASSWORD)
        self.assertNotContains(self.client.get(reverse("dashboard")), "Staff accounts")
        self.client.logout()
        self.client.login(username="boss", password=PASSWORD)
        self.assertContains(self.client.get(reverse("dashboard")), "Staff accounts")


class StaffCreateTests(TestCase):  # US-04
    def setUp(self):
        User.objects.create_superuser("boss", password=PASSWORD)
        self.client.login(username="boss", password=PASSWORD)

    def data(self, **kw):
        d = {
            "username": "newstaff",
            "first_name": "New",
            "last_name": "Staff",
            "password1": NEW_PASSWORD,
            "password2": NEW_PASSWORD,
        }
        d.update(kw)
        return d

    def test_create_staff_account_can_log_in(self):
        self.client.post(reverse("accounts:staff_create"), self.data())
        u = User.objects.get(username="newstaff")
        self.assertEqual(u.role, User.STAFF)
        self.assertTrue(u.is_active)
        self.assertTrue(u.check_password(NEW_PASSWORD))  # stored hashed
        self.assertNotEqual(u.password, NEW_PASSWORD)
        self.client.logout()
        self.assertTrue(self.client.login(username="newstaff", password=NEW_PASSWORD))

    def test_duplicate_username_rejected(self):
        self.client.post(reverse("accounts:staff_create"), self.data())
        r = self.client.post(reverse("accounts:staff_create"), self.data())
        self.assertContains(r, "already exists")
        self.assertEqual(User.objects.filter(username="newstaff").count(), 1)

    def test_password_mismatch_rejected(self):
        r = self.client.post(reverse("accounts:staff_create"), self.data(password2="different"))
        self.assertFalse(User.objects.filter(username="newstaff").exists())
        self.assertEqual(r.status_code, 200)
