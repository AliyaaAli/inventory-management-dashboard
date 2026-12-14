# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from products.models import Category, Product
from stock.models import StockMovement
from stock.services import record_movement, record_opening_stock

# Demo data lives here, not inside the code that uses it.
DEMO_CATEGORIES = ["Stationery", "Drinks", "Snacks"]
# (name, category, price, starting quantity, minimum level)
DEMO_PRODUCTS = [
    ("Notebook A5", "Stationery", "3.99", 40, 15),
    ("Ballpoint Pen (blue)", "Stationery", "1.25", 12, 20),
    ("Stapler", "Stationery", "8.50", 6, 5),
    ("Bottled Water 500ml", "Drinks", "1.50", 60, 24),
    ("Orange Juice 1L", "Drinks", "4.25", 4, 10),
    ("Granola Bar", "Snacks", "1.75", 30, 12),
]
# (product name, movement type, amount), recorded by the Staff user
DEMO_MOVEMENTS = [
    ("Notebook A5", StockMovement.IN, 20),
    ("Bottled Water 500ml", StockMovement.OUT, 18),
    ("Orange Juice 1L", StockMovement.OUT, 3),
]


class Command(BaseCommand):
    help = "Create demo users, categories and products for a demo (not for real shops)."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Password for the demo accounts")
        parser.add_argument("--admin-username", default="admin")
        parser.add_argument("--staff-username", default="sam")

    def handle(self, *args, **options):
        admin_name, staff_name = options["admin_username"], options["staff_username"]
        if User.objects.filter(username__in=[admin_name, staff_name]).exists():
            raise CommandError("Demo users already exist. Use --admin-username/--staff-username.")
        password = options["password"]
        admin = User.objects.create_superuser(
            admin_name, password=password, first_name="Aliya", last_name="Owner"
        )
        staff = User.objects.create_user(
            staff_name, password=password, first_name="Sam", last_name="Clerk", role=User.STAFF
        )

        categories = {name: Category.objects.create(name=name) for name in DEMO_CATEGORIES}
        products = {}
        for name, category, price, quantity, minimum in DEMO_PRODUCTS:
            product = Product.objects.create(
                name=name,
                category=categories[category],
                price=price,
                quantity=quantity,
                min_stock=minimum,
            )
            record_opening_stock(product, admin)
            products[name] = product
        for name, movement_type, amount in DEMO_MOVEMENTS:
            record_movement(products[name], staff, movement_type, amount)
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data created. Users: {admin_name} (Admin) and {staff_name} (Staff)."
            )
        )
