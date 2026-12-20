# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 3
from django import forms

from products.models import Category

from .services import MAX_AMOUNT


class StockChangeForm(forms.Form):
    amount = forms.IntegerField(
        min_value=1,
        max_value=MAX_AMOUNT,
        label="Amount",
        error_messages={
            "required": "Enter an amount.",
            "invalid": "Enter a whole number, like 5.",
            "min_value": "Enter an amount of 1 or more.",
            "max_value": f"Enter an amount of {MAX_AMOUNT:,} or less.",
        },
    )


class ReportFilterForm(forms.Form):
    """US-26 (date range) and US-27 (category). All fields are optional and work together."""

    date_from = forms.DateField(
        label="From",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
        error_messages={"invalid": "Enter the start date as YYYY-MM-DD."},
    )
    date_to = forms.DateField(
        label="To",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
        error_messages={"invalid": "Enter the end date as YYYY-MM-DD."},
    )
    category = forms.ModelChoiceField(
        label="Category",
        queryset=Category.objects.all(),
        required=False,
        empty_label="All categories",
        error_messages={"invalid_choice": "Choose a category from the list."},
    )

    def clean(self):
        data = super().clean()
        start, end = data.get("date_from"), data.get("date_to")
        if start and end and start > end:
            self.add_error("date_from", "The start date cannot be after the end date.")
        return data
