# Inventory Management Dashboard

CPAN 359 final project, team **Scrumventory**. A web app for small shops to track products and stock, record Stock In / Stock Out, see what is running low, and review every stock change in a report.

## Status (end of Sprint 3)
Working: login/logout, Admin and Staff roles, staff accounts (create, edit, deactivate, reactivate), change own password, categories, products (add, edit, delete, details, search, filter), minimum levels and the "Low" label, Stock In, Stock Out, product stock history, dashboard (totals, low stock, recent activity), movement report with date and category filters, and CSV export. 103 automated tests.
Not built (backlog): US-31, a note on each stock change.

## Requirements
Python 3.10 or newer (tested with Python 3.13 and Django 6.1). No database server needed (SQLite). Packages: Django and WhiteNoise, installed from `requirements.txt`.

## Run it on your computer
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

## Deploy it (public link)
See [DEPLOY.md](DEPLOY.md) for step-by-step instructions for PythonAnywhere (free). In short: set the environment variables below, run `migrate` and `collectstatic`, and point the web app at `config.wsgi`.

## Settings (environment variables, no code change needed)
| Variable | Meaning | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Secret key. **Required when `DJANGO_DEBUG=0`.** | development key |
| `DJANGO_DEBUG` | `1` = development, `0` = deployed | `1` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names | `localhost,127.0.0.1,testserver` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated, e.g. `https://yourname.pythonanywhere.com` | empty |
| `DJANGO_DB_PATH` | Path of the SQLite file | `db.sqlite3` in the project folder |
| `SHOP_NAME`, `CURRENCY_SYMBOL` | Name and currency shown in the pages | `Inventory Dashboard`, `$` |

Never commit passwords, secret keys or `.env` files.

## Structure
- `accounts/` login, roles (Admin/Staff), staff accounts, change password
- `products/` categories, products, search, filter, details, delete
- `stock/` Stock In/Out, history, low-stock list, movement report and CSV export (`services.py` holds the stock rules)
- `config/` settings, dashboard
- `templates/`, `static/` pages and CSS

## Code ownership (author line at the top of every file)
| Member | Student no. | Area |
|---|---|---|
| Aliya Ali | N01691766 | `accounts/` (login, roles, staff create/edit/deactivate/reactivate, change password), `seed_demo` |
| Kaushalya Satharasinghe | N01718508 | `stock/` rules, history and report: models, services, forms, admin, `reports.py`, tests |
| Yaroslav Rudskyi | N01683204 | `products/` models, forms, views, urls; search, filter, details, delete; category pages |
| Muhammad Mustafa | N01631225 | project config and deployment settings, base layout, dashboard, product list/form pages, low-stock view, CSS |

Django's auto-generated migration files and empty `__init__.py` files have no author line.
