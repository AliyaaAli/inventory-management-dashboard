# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django import forms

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
