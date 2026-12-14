# Inventory Management Dashboard

CPAN 359 final project, team **Scrumventory**. A web app for small shops to track products and stock, record Stock In / Stock Out, and see what is running low.

## Status (end of Sprint 2)
Working: login/logout, Admin and Staff roles, create staff accounts, categories, products (add/edit/list), minimum levels, Stock In, Stock Out, history log, low-stock list. 45 automated tests.
Planned for Sprint 3: dashboard widgets, search/filter, product details and history, delete product, staff edit/deactivate, movement report.

## Requirements
Python 3.10 or newer. No database server needed (SQLite).

## Run it
```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser  # this first account becomes the shop Admin
python manage.py runserver
```
Open http://127.0.0.1:8000/ and log in.

Optional demo data (sample products, an Admin `admin` and a Staff user `sam`):
```bash
python manage.py seed_demo --password "choose-a-password"
```

## Tests
```bash
python manage.py test
```

## Structure
- `accounts/` login, roles (Admin/Staff), staff accounts
- `products/` categories and products
- `stock/` Stock In/Out, history log (`services.py` holds the stock rules), low-stock list
- `templates/`, `static/` pages and CSS

The history log can be viewed (read-only) at `/django-admin/` by the Admin until the Sprint 3 screens are built.

## Settings and secrets
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS` are read from environment variables. Never commit passwords or `.env` files.

## Code ownership (author line at the top of every file)
| Member | Student no. | Area |
|---|---|---|
| Aliya Ali | N01691766 | `accounts/` (login, roles, staff), `seed_demo`, `products/tests.py` |
| Kaushalya Satharasinghe | N01718508 | `stock/` rules and history: models, services, forms, admin, tests |
| Yaroslav Rudskyi | N01683204 | `products/` models, forms, views, urls; category pages |
| Muhammad Mustafa | N01631225 | project config, base layout, dashboard, product list/form pages, low-stock view, CSS |

Django's auto-generated migration files and empty `__init__.py` files have no author line.
