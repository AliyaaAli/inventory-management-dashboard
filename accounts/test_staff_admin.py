# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 3
"""Tests for US-05 (edit/deactivate staff), US-30 (reactivate) and US-06 (change password)."""

from django.test import TestCase
from django.urls import reverse

from stock.models import StockMovement

from .models import User

# Test-only values, defined once.
PASSWORD = "S3cure-pass!"
NEW_PASSWORD = "Tr1cky-pass-77"


class StaffAdminBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password=PASSWORD)
        self.staff = User.objects.create_user("sam", password=PASSWORD, first_name="Sam")

    def login(self, username="boss", password=PASSWORD):
        return self.client.login(username=username, password=password)


class EditStaffTests(StaffAdminBase):  # US-05
    def test_admin_edits_name_and_username(self):
        self.login()
        r = self.client.post(
            reverse("accounts:staff_edit", args=[self.staff.pk]),
            {"username": "sam2", "first_name": "Samantha", "last_name": "Clerk"},
            follow=True,
        )
        self.staff.refresh_from_db()
        self.assertEqual((self.staff.username, self.staff.first_name), ("sam2", "Samantha"))
        self.assertContains(r, "was updated")
        self.assertEqual(self.staff.role, User.STAFF)

    def test_username_must_be_unique(self):
        self.login()
        r = self.client.post(
            reverse("accounts:staff_edit", args=[self.staff.pk]),
            {"username": "boss", "first_name": "Sam", "last_name": ""},
        )
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "already exists")

    def test_staff_cannot_open_edit_page(self):
        self.login("sam")
        r = self.client.get(reverse("accounts:staff_edit", args=[self.staff.pk]))
        self.assertEqual(r.status_code, 403)

    def test_admin_account_is_not_editable_here(self):
        self.login()
        r = self.client.get(reverse("accounts:staff_edit", args=[self.admin.pk]))
        self.assertEqual(r.status_code, 404)


class DeactivateTests(StaffAdminBase):  # US-05, US-30
    def test_deactivated_user_cannot_log_in_and_history_stays(self):
        from products.models import Category, Product
        from stock.services import record_movement

        product = Product.objects.create(
            name="Pen", category=Category.objects.create(name="C"), price="1", quantity=5
        )
        record_movement(product, self.staff, StockMovement.IN, 2)
        self.login()
        url = reverse("accounts:staff_deactivate", args=[self.staff.pk])
        self.assertContains(self.client.get(url), "Yes, deactivate")
        self.client.post(url)
        self.staff.refresh_from_db()
        self.assertFalse(self.staff.is_active)
        self.client.logout()
        self.assertFalse(self.login("sam"))
        self.assertEqual(StockMovement.objects.filter(user=self.staff).count(), 1)

    def test_logged_in_user_is_signed_out_when_deactivated(self):
        staff_client = self.client_class()
        staff_client.login(username="sam", password=PASSWORD)
        self.assertEqual(staff_client.get(reverse("dashboard")).status_code, 200)
        self.staff.is_active = False
        self.staff.save()
        self.assertEqual(staff_client.get(reverse("dashboard")).status_code, 302)

    def test_admin_cannot_deactivate_own_account(self):
        self.login()
        r = self.client.post(
            reverse("accounts:staff_deactivate", args=[self.admin.pk]), follow=True
        )
        self.assertContains(r, "You cannot deactivate your own account")
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_other_admin_cannot_be_deactivated_here(self):
        other = User.objects.create_superuser("boss2", password=PASSWORD)
        self.login()
        self.client.post(reverse("accounts:staff_deactivate", args=[other.pk]))
        other.refresh_from_db()
        self.assertTrue(other.is_active)

    def test_reactivate_lets_the_user_log_in_again(self):
        self.staff.is_active = False
        self.staff.save()
        self.login()
        self.client.post(reverse("accounts:staff_reactivate", args=[self.staff.pk]))
        self.staff.refresh_from_db()
        self.assertTrue(self.staff.is_active)
        self.client.logout()
        self.assertTrue(self.login("sam"))

    def test_get_does_not_change_anything(self):
        self.login()
        self.client.get(reverse("accounts:staff_deactivate", args=[self.staff.pk]))
        self.staff.refresh_from_db()
        self.assertTrue(self.staff.is_active)

    def test_staff_cannot_deactivate_anyone(self):
        self.login("sam")
        r = self.client.post(reverse("accounts:staff_deactivate", args=[self.admin.pk]))
        self.assertEqual(r.status_code, 403)


class ChangePasswordTests(StaffAdminBase):  # US-06
    def change(self, old, new):
        return self.client.post(
            reverse("accounts:password_change"),
            {"old_password": old, "new_password1": new, "new_password2": new},
            follow=True,
        )

    def test_change_password_hashes_new_and_old_stops_working(self):
        self.login("sam")
        r = self.change(PASSWORD, NEW_PASSWORD)
        self.assertContains(r, "Your password was changed")
        self.staff.refresh_from_db()
        self.assertNotEqual(self.staff.password, NEW_PASSWORD)  # stored hashed
        self.client.logout()
        self.assertFalse(self.login("sam", PASSWORD))
        self.assertTrue(self.login("sam", NEW_PASSWORD))

    def test_wrong_current_password_changes_nothing(self):
        self.login("sam")
        r = self.change("wrong-old-password", NEW_PASSWORD)
        self.assertContains(r, "old password was entered incorrectly")
        self.client.logout()
        self.assertTrue(self.login("sam", PASSWORD))

    def test_weak_new_password_is_rejected(self):
        self.login("sam")
        r = self.change(PASSWORD, "12345678")
        self.assertEqual(r.status_code, 200)
        self.client.logout()
        self.assertTrue(self.login("sam", PASSWORD))

    def test_login_required(self):
        r = self.client.get(reverse("accounts:password_change"))
        self.assertEqual(r.status_code, 302)
