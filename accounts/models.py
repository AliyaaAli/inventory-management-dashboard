# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """A shop user. The role decides which pages the user may open (US-03)."""

    ADMIN = "admin"
    STAFF = "staff"
    ROLE_CHOICES = [(ADMIN, "Admin"), (STAFF, "Staff")]

    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=STAFF)

    def save(self, *args, **kwargs):
        # An account made with `createsuperuser` is the shop's first Admin (US-29).
        if self.is_superuser:
            self.role = self.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_shop_admin(self):
        return self.role == self.ADMIN

    @property
    def display_name(self):
        return self.get_full_name() or self.username
