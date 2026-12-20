# Deploying the Inventory Management Dashboard on PythonAnywhere (free)

You need a free account at https://www.pythonanywhere.com . Replace `YOURNAME` with your PythonAnywhere user name everywhere below.

## 1. Get the code
Open **Consoles > Bash** and run:
```bash
git clone https://github.com/AliyaaAli/inventory-management-dashboard.git
cd inventory-management-dashboard
python3.12 -m venv ~/venv-inventory        # use any Python 3.10+ that your account offers
source ~/venv-inventory/bin/activate
pip install -r requirements.txt
```

## 2. Create the web app
**Web > Add a new web app > Manual configuration** and choose the same Python version as in step 1.
On the Web page set:
- **Source code** and **Working directory**: `/home/YOURNAME/inventory-management-dashboard`
- **Virtualenv**: `/home/YOURNAME/venv-inventory`
- **Force HTTPS**: Enabled

## 3. Edit the WSGI file
Click the WSGI configuration file link, delete everything and paste (set your own long random secret key; make one with `python -c "import secrets; print(secrets.token_urlsafe(60))"`):
```python
import os, sys

path = "/home/YOURNAME/inventory-management-dashboard"
if path not in sys.path:
    sys.path.insert(0, path)

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "0"
os.environ["DJANGO_SECRET_KEY"] = "PASTE-YOUR-LONG-RANDOM-KEY-HERE"
os.environ["DJANGO_ALLOWED_HOSTS"] = "YOURNAME.pythonanywhere.com"
os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://YOURNAME.pythonanywhere.com"

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

## 4. Create the database and the first accounts
Back in the Bash console (virtualenv active, same variables set):
```bash
export DJANGO_DEBUG=0 DJANGO_SECRET_KEY="PASTE-THE-SAME-KEY" DJANGO_ALLOWED_HOSTS=YOURNAME.pythonanywhere.com
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo --password "choose-a-demo-password"     # optional demo data and accounts
# or, for a real shop:   python manage.py createsuperuser
```

## 5. Static files
On the Web page, under **Static files**, add: URL `/static/`, Directory `/home/YOURNAME/inventory-management-dashboard/staticfiles`. (WhiteNoise also serves them, so this is a backup.)

## 6. Reload and test
Press the green **Reload** button. Open `https://YOURNAME.pythonanywhere.com/`, log in, and check the dashboard.

## Troubleshooting
- **"Set DJANGO_SECRET_KEY when DJANGO_DEBUG is 0"**: the key is missing in the WSGI file or the console.
- **Page shows no style**: run `collectstatic` again and press Reload.
- **Login says "CSRF verification failed"**: check `DJANGO_CSRF_TRUSTED_ORIGINS` is exactly `https://YOURNAME.pythonanywhere.com`.
- **Error pages**: see the **Error log** link on the Web page.
- Free accounts must press **Run until 3 months from today** on the Web page now and then, or the site is switched off.
