# Author: Muhammad Mustafa (N01631225)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.conf import settings


def shop(request):
    """Make the shop name and currency symbol available in every template."""
    return {"shop_name": settings.SHOP_NAME, "currency": settings.CURRENCY_SYMBOL}
