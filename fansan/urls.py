from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.urls import path, include, re_path
from django.views.static import serve

from core.views import robots_txt, sitemap_xml


def redirect_to_panel(request):
    return redirect("https://panel.fansan-industrie.com/")


def redirect_to_catalogue(request):
    return redirect("catalog:category_list", permanent=True)


urlpatterns = [
    path("robots.txt", robots_txt, name="robots_txt"),
    path("sitemap.xml", sitemap_xml, name="sitemap_xml"),
    path("admin/", redirect_to_panel),
    path("products/", redirect_to_catalogue),
    path("products", redirect_to_catalogue),
    path("produits/", redirect_to_catalogue),
    path("produits", redirect_to_catalogue),
    path("panel/", include("fansan.panel_urls")),
    path("", include("core.urls")),
    path("catalogue/", include("catalog.urls")),
    path("partenaires/", include("partners.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
else:
    # Permet de servir les médias (photos de produits, logos) en production
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
