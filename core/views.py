from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count, Q

from catalog.models import Product, Category
from partners.models import Partner
from .forms import ContactForm
from .models import SiteSettings, CMSPage


def _render_cms_page(request, page):
    tpl = "core/cms_page_standalone.html" if page.layout_mode == "standalone" else "core/cms_page_layout.html"
    return render(request, tpl, {"page": page})


def home(request):
    cms_home = CMSPage.objects.filter(is_published=True, is_homepage=True).first()
    if cms_home and request.GET.get("default") != "1":
        return _render_cms_page(request, cms_home)

    settings_obj = SiteSettings.load()
    categories = Category.objects.filter(is_active=True).annotate(
        prod_count=Count('products', filter=Q(products__is_active=True))
    )
    featured_products = (
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related('category', 'brand')[:6]
    )
    partners = Partner.objects.filter(is_active=True)[:10]
    context = {
        "settings_obj": settings_obj,
        "categories": categories,
        "featured_products": featured_products,
        "partners": partners,
    }
    return render(request, "core/home.html", context)


def cms_page_detail(request, slug):
    """Affiche une page personnalisée créée avec le CMS GrapesJS."""
    if request.user.is_authenticated and request.user.is_staff:
        page = get_object_or_404(CMSPage, slug=slug)
    else:
        page = get_object_or_404(CMSPage, slug=slug, is_published=True)
    return _render_cms_page(request, page)


def about(request):
    settings_obj = SiteSettings.load()
    return render(request, "core/about.html", {"settings_obj": settings_obj})


def contact(request):
    settings_obj = SiteSettings.load()
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Votre message a bien été envoyé. Notre équipe vous répondra rapidement."
            )
            return redirect("core:contact")
    else:
        form = ContactForm()
    return render(request, "core/contact.html", {"form": form, "settings_obj": settings_obj})


def robots_txt(request):
    """Génère un fichier robots.txt dynamique conforme aux standards SEO."""
    from django.http import HttpResponse
    content = (
        "# robots.txt pour FAN SAN Industrie (https://fansan-industrie.com)\n"
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin/\n"
        "Disallow: /backend/\n"
        "Disallow: /panel/\n\n"
        "# Sitemap XML officiel\n"
        "Sitemap: https://fansan-industrie.com/sitemap.xml\n"
    )
    resp = HttpResponse(content, content_type="text/plain; charset=utf-8")
    resp["Cache-Control"] = "public, max-age=86400"
    return resp


def sitemap_xml(request):
    """
    Génère un sitemap XML dynamique complet et valide selon le protocole sitemaps.org 0.9.
    Intègre automatiquement toutes les pages statiques, catégories et fiches produits actives.
    """
    from datetime import datetime
    from django.http import HttpResponse

    base_url = "https://fansan-industrie.com"
    today_str = datetime.now().strftime("%Y-%m-%d")

    # 1. Pages Statiques Principales
    urls = [
        {"loc": f"{base_url}/", "changefreq": "daily", "priority": "1.0", "lastmod": today_str},
        {"loc": f"{base_url}/catalogue/", "changefreq": "daily", "priority": "0.9", "lastmod": today_str},
        {"loc": f"{base_url}/partenaires/", "changefreq": "weekly", "priority": "0.8", "lastmod": today_str},
        {"loc": f"{base_url}/a-propos/", "changefreq": "monthly", "priority": "0.7", "lastmod": today_str},
        {"loc": f"{base_url}/contact/", "changefreq": "monthly", "priority": "0.8", "lastmod": today_str},
        {"loc": f"{base_url}/catalogue/recherche/", "changefreq": "weekly", "priority": "0.6", "lastmod": today_str},
    ]

    # 2. Catégories Dynamiques
    for cat in Category.objects.filter(is_active=True):
        urls.append({
            "loc": f"{base_url}{cat.get_absolute_url()}",
            "changefreq": "weekly",
            "priority": "0.85",
            "lastmod": today_str,
        })

    # 3. Fiches Produits Dynamiques
    for prod in Product.objects.filter(is_active=True):
        prod_lastmod = prod.updated_at.strftime("%Y-%m-%d") if prod.updated_at else today_str
        urls.append({
            "loc": f"{base_url}{prod.get_absolute_url()}",
            "changefreq": "weekly",
            "priority": "0.80",
            "lastmod": prod_lastmod,
        })

    # 4. Pages CMS Publiées
    for cp in CMSPage.objects.filter(is_published=True, is_homepage=False):
        cp_lastmod = cp.updated_at.strftime("%Y-%m-%d") if cp.updated_at else today_str
        urls.append({
            "loc": f"{base_url}{cp.get_absolute_url()}",
            "changefreq": "weekly",
            "priority": "0.80",
            "lastmod": cp_lastmod,
        })

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
        '        xsi:schemaLocation="http://www.sitemaps.org/schemas/sitemap/0.9',
        '        http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd">',
    ]

    for item in urls:
        xml_lines.append("  <url>")
        xml_lines.append(f"    <loc>{item['loc']}</loc>")
        xml_lines.append(f"    <lastmod>{item['lastmod']}</lastmod>")
        xml_lines.append(f"    <changefreq>{item['changefreq']}</changefreq>")
        xml_lines.append(f"    <priority>{item['priority']}</priority>")
        xml_lines.append("  </url>")

    xml_lines.append("</urlset>")
    xml_content = "\n".join(xml_lines)

    resp = HttpResponse(xml_content, content_type="application/xml; charset=utf-8")
    resp["Cache-Control"] = "public, max-age=3600"
    return resp

