from django.conf import settings
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import path, re_path
from django.views.static import serve

from fansan import panel_views

# Configuration d'URLs dédiée pour le sous-domaine panel.fansan-industrie.com
urlpatterns = [
    path("", panel_views.panel_home, name="panel_home"),
    path("login/", panel_views.panel_login_view, name="panel_login"),
    path("logout/", panel_views.panel_logout_view, name="panel_logout"),

    # Catalogue & Produits
    path("produits/", panel_views.panel_products, name="panel_products"),
    path("produits/nouveau/", panel_views.panel_product_create, name="panel_product_create"),
    path("produits/<slug:slug>/", panel_views.panel_product_edit, name="panel_product_edit"),
    path("produits/<slug:slug>/supprimer/", panel_views.panel_product_delete, name="panel_product_delete"),
    path("vitrine/", panel_views.panel_vitrine, name="panel_vitrine"),

    # Catégories & Marques
    path("categories/", panel_views.panel_categories, name="panel_categories"),
    path("marques/", panel_views.panel_brands, name="panel_brands"),

    # Réseau Partenaires
    path("partenaires/", panel_views.panel_partners, name="panel_partners"),

    # CMS & Constructeur Visuel GrapesJS
    path("cms/", panel_views.panel_cms_list, name="panel_cms_list"),
    path("cms/nouveau/", panel_views.panel_cms_create, name="panel_cms_create"),
    path("cms/editeur/<int:pk>/", panel_views.panel_cms_builder, name="panel_cms_builder"),
    path("cms/dupliquer/<int:pk>/", panel_views.panel_cms_duplicate, name="panel_cms_duplicate"),
    path("cms/supprimer/<int:pk>/", panel_views.panel_cms_delete, name="panel_cms_delete"),
    path("cms/medias/", panel_views.panel_cms_media, name="panel_cms_media"),
    path("cms/api/save/<int:pk>/", panel_views.panel_cms_save_api, name="panel_cms_save_api"),
    path("cms/api/settings/<int:pk>/", panel_views.panel_cms_settings_api, name="panel_cms_settings_api"),
    path("cms/api/upload-asset/", panel_views.panel_cms_upload_asset, name="panel_cms_upload_asset"),
    path("cms/api/delete-asset/<int:pk>/", panel_views.panel_cms_delete_asset, name="panel_cms_delete_asset"),

    # Messages & Demandes de Devis
    path("messages/", panel_views.panel_messages, name="panel_messages"),
    path("messages/<int:pk>/", panel_views.panel_message_detail, name="panel_message_detail"),
    path("messages/<int:pk>/supprimer/", panel_views.panel_message_delete, name="panel_message_delete"),

    # Comptes, Équipe, Profil & Paramètres
    path("equipe/", panel_views.panel_team, name="panel_team"),
    path("profil/", panel_views.panel_profil, name="panel_profil"),
    path("parametres/", panel_views.panel_settings, name="panel_settings"),

    # Redirection de courtoisie si l'utilisateur saisit /admin/ sur le panel
    path("admin/", lambda req: redirect("panel_home")),
    # Accès de secours Django Admin brut si nécessaire
    path("django-admin/", admin.site.urls),
]

if not settings.DEBUG:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
