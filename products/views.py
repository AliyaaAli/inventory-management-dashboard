# Author: Yaroslav Rudskyi (N01683204)
# Team: Scrumventory | CPAN 359 | Sprint 3
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from django.views.generic.base import TemplateView

from accounts.mixins import AdminRequiredMixin
from stock.services import record_opening_stock

from .forms import CategoryForm, ProductCreateForm, ProductEditForm, ProductFilterForm
from .models import Category, Product


# ----- Categories (US-07) -----
class CategoryListView(AdminRequiredMixin, TemplateView):
    template_name = "products/category_list.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Count only products that are not deleted (US-12).
        ctx["categories"] = Category.objects.annotate(
            product_count=Count("products", filter=Q(products__is_active=True))
        )
        ctx["form"] = kwargs.get("form") or CategoryForm()
        return ctx

    def post(self, request, *args, **kwargs):
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"Category '{category.name}' was added.")
            return redirect("products:category_list")
        return self.render_to_response(self.get_context_data(form=form))


class CategoryRenameView(AdminRequiredMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "products/category_form.html"
    success_url = reverse_lazy("products:category_list")

    def form_valid(self, form):
        messages.success(self.request, f"Category was renamed to '{form.instance.name}'.")
        return super().form_valid(form)


class CategoryDeleteView(AdminRequiredMixin, TemplateView):
    template_name = "products/category_confirm_delete.html"

    def get_category(self):
        return get_object_or_404(Category, pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["category"] = self.get_category()
        return ctx

    def post(self, request, *args, **kwargs):
        category = self.get_category()
        count = category.products.filter(is_active=True).count()
        if count:
            messages.error(
                request,
                f"'{category.name}' cannot be deleted because it still has {count} product(s). "
                "Move or delete them first.",
            )
        elif category.products.exists():
            # Deleted products stay in the database so their history is kept (US-12).
            messages.error(
                request,
                f"'{category.name}' cannot be deleted because deleted products that belong to it "
                "are kept for the stock history.",
            )
        else:
            category.delete()
            messages.success(request, f"Category '{category.name}' was deleted.")
        return redirect("products:category_list")


# ----- Products (US-08, US-09, US-11, US-15) -----
class ProductListView(LoginRequiredMixin, ListView):
    """US-09 list, with search (US-13), category filter (US-14) and the Low label (US-21)."""

    template_name = "products/product_list.html"
    context_object_name = "products"

    def get_filter_form(self):
        if not hasattr(self, "_filter_form"):
            self._filter_form = ProductFilterForm(self.request.GET or None)
        return self._filter_form

    def get_queryset(self):
        products = Product.objects.active().select_related("category")
        form = self.get_filter_form()
        if form.is_bound and form.is_valid():
            products = products.search(form.cleaned_data["q"]).in_category(
                form.cleaned_data["category"]
            )
        return products

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = self.get_filter_form()
        ctx["filter_form"] = form
        ctx["is_filtered"] = form.is_bound and form.is_valid() and any(form.cleaned_data.values())
        return ctx


class ProductDetailView(LoginRequiredMixin, DetailView):
    """US-10: everything about one product on one page."""

    template_name = "products/product_detail.html"
    context_object_name = "product"

    def get_queryset(self):
        return Product.objects.active().select_related("category")


class ProductDeleteView(AdminRequiredMixin, TemplateView):
    """US-12: the Admin confirms, then the product is hidden. Its history is kept."""

    template_name = "products/product_confirm_delete.html"

    def get_product(self):
        return get_object_or_404(Product.objects.active(), pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["product"] = self.get_product()
        return ctx

    def post(self, request, *args, **kwargs):
        product = self.get_product()
        product.is_active = False
        product.save(update_fields=["is_active"])
        messages.success(request, f"Product '{product.name}' was deleted. Its history is kept.")
        return redirect("products:product_list")


class ProductCreateView(AdminRequiredMixin, CreateView):
    form_class = ProductCreateForm
    template_name = "products/product_form.html"
    success_url = reverse_lazy("products:product_list")

    def dispatch(self, request, *args, **kwargs):
        # Pre-condition of US-08: at least one category exists.
        if (
            request.user.is_authenticated
            and request.user.is_shop_admin
            and not Category.objects.exists()
        ):
            messages.error(request, "Add at least one category before adding a product.")
            return redirect("products:category_list")
        return super().dispatch(request, *args, **kwargs)

    @transaction.atomic
    def form_valid(self, form):
        self.object = form.save()
        record_opening_stock(
            self.object, self.request.user
        )  # starting quantity = first history entry
        messages.success(
            self.request,
            f"Product '{self.object.name}' was added with {self.object.quantity} in stock.",
        )
        return redirect(self.get_success_url())


class ProductEditView(AdminRequiredMixin, UpdateView):
    model = Product
    form_class = ProductEditForm
    template_name = "products/product_form.html"
    success_url = reverse_lazy("products:product_list")

    def get_queryset(self):
        return Product.objects.active()

    def form_valid(self, form):
        messages.success(self.request, f"Product '{form.instance.name}' was updated.")
        return super().form_valid(form)
