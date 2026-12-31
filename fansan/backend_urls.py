from django.urls import path
from fansan.backend_views import (
    backend_dashboard_view,
    backend_login_view,
    backend_logout_view,
    backend_api_view
)

urlpatterns = [
    # Dashboard de santé et performances
    path("", backend_dashboard_view, name="backend_dashboard"),
    # Authentification avec identifiants Django Admin
    path("login/", backend_login_view, name="backend_login"),
    path("logout/", backend_logout_view, name="backend_logout"),
    # API JSON pour systèmes de monitoring (protégée par authentification)
    path("api/health-check/", backend_api_view, name="backend_api_health"),
    path("api/", backend_api_view, name="backend_api_root"),
    path("health/", backend_api_view, name="backend_health"),
]
