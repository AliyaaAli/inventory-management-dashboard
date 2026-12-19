# Author: Yaroslav Rudskyi (N01683204)
# Team: Scrumventory | CPAN 359 | Sprint 3
from django import forms

from stock.services import MAX_QUANTITY

from .models import Category, Product

NUMBER_ERRORS = {
    "invalid": "Enter a whole number.",
    "min_value": "This value cannot be negative.",
    "max_value": f"Enter a number of {MAX_QUANTITY:,} or less.",
}


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
        error_messages = {
            "name": {
                "unique": "A category with this name already exists.",
                "required": "Enter a category name.",
            }
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        # "drinks" and "Drinks" are the same category.
        same = Category.objects.filter(name__iexact=name).exclude(pk=self.instance.pk)
        if same.exists():
            raise forms.ValidationError("A category with this name already exists.")
        return name


class ProductFilterForm(forms.Form):
    """US-13 (search by name) and US-14 (filter by category). Both are optional."""

    q = forms.CharField(label="Search by name", max_length=120, required=False)
    category = forms.ModelChoiceField(
        label="Category",
        queryset=Category.objects.all(),
        required=False,
        empty_label="All categories",
        error_messages={"invalid_choice": "Choose a category from the list."},
    )

    def clean_q(self):
        return self.cleaned_data["q"].strip()


class ProductCreateForm(forms.ModelForm):
    """US-08 (with the minimum level from US-15). The quantity here is the opening stock."""

    quantity = forms.IntegerField(
        label="Starting quantity",
        min_value=0,
        max_value=MAX_QUANTITY,
        initial=0,
        error_messages=NUMBER_ERRORS,
    )
    min_stock = forms.IntegerField(
        label="Minimum level",
        min_value=0,
        max_value=MAX_QUANTITY,
        initial=0,
        error_messages=NUMBER_ERRORS,
        help_text="A product is low on stock when its quantity is less than this number.",
    )

    class Meta:
        model = Product
        fields = ["name", "category", "price", "quantity", "min_stock"]
        error_messages = {
            "name": {"required": "Enter a product name."},
            "category": {"required": "Choose a category."},
            "price": {
                "required": "Enter a price.",
                "invalid": "Enter the price as a number, like 3.99.",
            },
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Enter a product name.")
        return name

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 0:
            raise forms.ValidationError("The price cannot be negative.")
        return price


class ProductEditForm(forms.ModelForm):
    """US-11 and US-15. The quantity is NOT here: Stock In and Stock Out change it."""

    min_stock = forms.IntegerField(
        label="Minimum level",
        min_value=0,
        max_value=MAX_QUANTITY,
        error_messages=NUMBER_ERRORS,
        help_text="A product is low on stock when its quantity is less than this number.",
    )

    class Meta:
        model = Product
        fields = ["name", "category", "price", "min_stock"]
        error_messages = {
            "name": {"required": "Enter a product name."},
            "category": {"required": "Choose a category."},
            "price": {
                "required": "Enter a price.",
                "invalid": "Enter the price as a number, like 3.99.",
            },
        }

    clean_name = ProductCreateForm.clean_name
    clean_price = ProductCreateForm.clean_price
