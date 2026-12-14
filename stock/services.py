# Author: Kaushalya Satharasinghe (N01718508)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.db import transaction

from products.models import Product

from .models import StockMovement

# Limits so absurd numbers cannot crash the database or break reports.
MAX_AMOUNT = 1_000_000  # most units in one Stock In / Stock Out
MAX_QUANTITY = 100_000_000  # most units of one product in stock


class StockError(Exception):
    """A stock change that breaks a business rule. The message is shown to the user."""


@transaction.atomic
def record_opening_stock(product, user):
    """The starting quantity of a new product is its first history entry (US-08, US-18)."""
    return StockMovement.objects.create(
        product=product,
        user=user,
        movement_type=StockMovement.OPENING,
        amount=product.quantity,
        quantity_after=product.quantity,
    )


@transaction.atomic
def record_movement(product, user, movement_type, amount):
    """Apply Stock In / Stock Out and save its history entry together (US-16 to US-18).

    The quantity change and the history entry are in one transaction, so one cannot be saved
    without the other. Stock Out can never take the quantity below zero.
    """
    if movement_type not in (StockMovement.IN, StockMovement.OUT):
        raise StockError("Unknown stock change type.")
    if not isinstance(amount, int) or amount < 1:
        raise StockError("Enter an amount of 1 or more.")
    if amount > MAX_AMOUNT:
        raise StockError(f"Enter an amount of {MAX_AMOUNT:,} or less.")

    locked = Product.objects.select_for_update().get(pk=product.pk)
    if movement_type == StockMovement.OUT:
        if amount > locked.quantity:
            raise StockError(
                f"Not enough stock. Only {locked.quantity} in stock, "
                f"so you cannot remove {amount}."
            )
        locked.quantity -= amount
    else:
        if locked.quantity + amount > MAX_QUANTITY:
            raise StockError(
                f"Too much stock. One product can hold at most {MAX_QUANTITY:,} units."
            )
        locked.quantity += amount
    locked.save(update_fields=["quantity"])

    return StockMovement.objects.create(
        product=locked,
        user=user,
        movement_type=movement_type,
        amount=amount,
        quantity_after=locked.quantity,
    )
