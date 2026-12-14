# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib.auth.forms import UserCreationForm

from .models import User


class StaffCreateForm(UserCreationForm):
    """US-04: the Admin creates a Staff account. The role is always Staff."""

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.STAFF
        user.is_active = True
        if commit:
            user.save()
        return user
