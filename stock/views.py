# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import FormView, ListView

from products.models import Product

from .forms import StockChangeForm
from .models import StockMovement
from .services import StockError, record_movement


class StockChangeView(LoginRequiredMixin, FormView):
    """Stock In (US-16) and Stock Out (US-17). Both Admin and Staff may use them."""

    form_class = StockChangeForm
    template_name = "stock/stock_form.html"
    movement_type = StockMovement.IN

    def get_product(self):
        return get_object_or_404(Product.objects.active(), pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["product"] = self.get_product()
        ctx["is_in"] = self.movement_type == StockMovement.IN
        ctx["title"] = "Stock In" if ctx["is_in"] else "Stock Out"
        return ctx

    def form_valid(self, form):
        product = self.get_product()
        try:
            movement = record_movement(
                product, self.request.user, self.movement_type, form.cleaned_data["amount"]
            )
        except StockError as error:
            form.add_error("amount", str(error))
            return self.form_invalid(form)
        label = movement.get_movement_type_display()
        messages.success(
            self.request,
            f"{label} saved: {product.name} is now {movement.quantity_after} in stock.",
        )
        return redirect("products:product_list")


class LowStockListView(LoginRequiredMixin, ListView):
    """US-20: products whose quantity is less than their minimum level."""

    template_name = "stock/low_stock.html"
    context_object_name = "products"

    def get_queryset(self):
        return Product.objects.low_stock().select_related("category")
