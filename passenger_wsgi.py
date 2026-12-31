import os
import sys

# Dossier racine du projet
project_home = os.path.dirname(os.path.abspath(__file__))
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Virtualenv cPanel (chargement automatique des packages installés)
possible_venv_paths = [
    '/home/qchpxuqd/virtualenv/fansan_site/3.11/lib/python3.11/site-packages',
    '/home/qchpxuqd/virtualenv/fansan_site/lib/python3.11/site-packages',
]
for venv_path in possible_venv_paths:
    if os.path.exists(venv_path) and venv_path not in sys.path:
        sys.path.insert(0, venv_path)

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fansan.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()

# Pré-chauffage immédiat du resolver d'URL et du cache Django en mémoire
try:
    from django.urls import resolve
    resolve('/')
    from core.models import SiteSettings
    SiteSettings.load()
except Exception:
    pass
