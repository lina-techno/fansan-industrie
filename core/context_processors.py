from django.core.cache import cache
from django.db.models import Count, Q
from .models import SiteSettings, CMSPage
from catalog.models import Category


def _get_cached_site_settings():
    settings = cache.get("fansan_site_settings")
    if settings is None:
        settings = SiteSettings.load()
        cache.set("fansan_site_settings", settings, 300)
    return settings


def _get_cached_header_categories():
    cats = cache.get("fansan_header_categories")
    if cats is None:
        cats = list(
            Category.objects.filter(is_active=True)
            .annotate(prod_count=Count("products", filter=Q(products__is_active=True)))
            .order_by("order", "name")
        )
        cache.set("fansan_header_categories", cats, 300)
    return cats


def _get_cached_nav_pages():
    pages = cache.get("fansan_cms_nav_pages")
    if pages is None:
        pages = list(
            CMSPage.objects.filter(is_published=True, show_in_nav=True, is_homepage=False)
            .order_by("nav_order", "title")
        )
        cache.set("fansan_cms_nav_pages", pages, 300)
    return pages


def _get_cached_footer_pages():
    pages = cache.get("fansan_cms_footer_pages")
    if pages is None:
        pages = list(
            CMSPage.objects.filter(is_published=True, show_in_footer=True, is_homepage=False)
            .order_by("nav_order", "title")
        )
        cache.set("fansan_cms_footer_pages", pages, 300)
    return pages


def site_settings(request):
    """Rend les réglages du site, catégories et pages CMS avec mise en cache ultra-rapide."""
    return {
        "site_settings": _get_cached_site_settings(),
        "header_categories": _get_cached_header_categories(),
        "cms_nav_pages": _get_cached_nav_pages(),
        "cms_footer_pages": _get_cached_footer_pages(),
    }
