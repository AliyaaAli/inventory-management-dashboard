# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 3
from django.contrib.auth.forms import UserCreationForm
from django import forms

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


class StaffEditForm(forms.ModelForm):
    """US-05: the Admin changes a Staff member's username or name. The role never changes."""

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name")
