import json
from functools import wraps
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from catalog.models import Brand, Category, Product, ProductImage
from core.models import ContactMessage, SiteSettings, CMSPage, CMSMedia, PanelUserAccess, get_user_panel_access
from partners.models import Partner, PartnerCategory

PAGE_PERMISSIONS_SCHEMA = [
    {"code": "dashboard", "label": "Tableau de bord", "desc": "Accès au pilotage général et indicateurs"},
    {"code": "products", "label": "Catalogue Produits", "desc": "Ajouter, modifier et supprimer les fiches"},
    {"code": "vitrine", "label": "Sélection Vitrine", "desc": "Gérer la mise en avant sur la page d'accueil"},
    {"code": "categories", "label": "Catégories & Familles", "desc": "Gestion des familles techniques du catalogue"},
    {"code": "brands", "label": "Marques (Makel...)", "desc": "Gestion des marques industrielles et logos"},
    {"code": "cms_media", "label": "Médiathèque CMS", "desc": "Gestionnaire de photos & médias"},
    {"code": "partners", "label": "Partenaires & Réseau", "desc": "Gestion des installateurs et distributeurs"},
    {"code": "messages", "label": "Messages & Devis", "desc": "Consultation et traitement des demandes"},
    {"code": "team", "label": "Comptes & Accès", "desc": "Gestion des comptes et des permissions"},
    {"code": "settings", "label": "Paramètres du site", "desc": "Configuration générale de l'entreprise"},
]


def _unique_slug(model_cls, base_text, instance_pk=None, max_length=140):
    """Génère un slug unique pour éviter toute erreur d'intégrité."""
    base_slug = slugify(base_text)[: max_length - 6] or "item"
    slug = base_slug
    counter = 2
    qs = model_cls.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug


def _base_context(request):
    """Contexte partagé par toutes les vues du Panel FAN SAN."""
    unread_messages_count = ContactMessage.objects.filter(is_read=False).count()
    total_products_count = Product.objects.count()
    featured_count = Product.objects.filter(is_featured=True).count()
    cms_pages_count = CMSPage.objects.count()
    user_access = get_user_panel_access(request.user) if request.user.is_authenticated else None
    return {
        "site_settings": SiteSettings.load(),
        "unread_messages_count": unread_messages_count,
        "total_products_count": total_products_count,
        "featured_count": featured_count,
        "cms_pages_count": cms_pages_count,
        "user_access": user_access,
        "page_permissions_schema": PAGE_PERMISSIONS_SCHEMA,
    }


def panel_login_required(view_func):
    """Décorateur vérifiant que l'utilisateur est connecté et membre du staff/admin."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_staff):
            login_url = reverse("panel_login")
            return redirect(f"{login_url}?next={request.path}")
        return view_func(request, *args, **kwargs)
    return _wrapped


def panel_permission_required(page_code):
    """Décorateur vérifiant que l'utilisateur a la permission d'accéder à la page demandée."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not (request.user.is_authenticated and request.user.is_staff):
                login_url = reverse("panel_login")
                return redirect(f"{login_url}?next={request.path}")
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            access = get_user_panel_access(request.user)
            if not getattr(access, f"can_{page_code}", False):
                messages.warning(
                    request,
                    f"Accès restreint : votre compte n'a pas l'autorisation d'accéder à cette section."
                )
                for code, url_name in [
                    ("dashboard", "panel_home"),
                    ("products", "panel_products"),
                    ("vitrine", "panel_vitrine"),
                    ("categories", "panel_categories"),
                    ("brands", "panel_brands"),
                    ("cms_media", "panel_cms_media"),
                    ("partners", "panel_partners"),
                    ("messages", "panel_messages"),
                    ("team", "panel_team"),
                    ("settings", "panel_settings"),
                ]:
                    if code != page_code and getattr(access, f"can_{code}", False):
                        return redirect(url_name)
                return redirect("panel_profil")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def panel_login_view(request):
    """Page de connexion sur-mesure aux couleurs de FAN SAN Industrie."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("panel_home")

    error = ""
    next_url = request.GET.get("next") or request.POST.get("next") or reverse("panel_home")

    if request.method == "POST":
        ident = (request.POST.get("username") or "").strip()
        password = (request.POST.get("password") or "").strip()

        user = authenticate(request, username=ident, password=password)
        if user is None and "@" in ident:
            matched_user = User.objects.filter(email__iexact=ident).first()
            if matched_user:
                user = authenticate(request, username=matched_user.username, password=password)

        if user is not None and user.is_active and user.is_staff:
            login(request, user)
            if not next_url or not next_url.startswith("/"):
                next_url = reverse("panel_home")
            return redirect(next_url)
        else:
            error = "Identifiants invalides ou droits insuffisants. Veuillez vérifier votre compte administrateur."

    ctx = {
        "error": error,
        "next_url": next_url,
        "site_settings": SiteSettings.load(),
    }
    return render(request, "panel/login.html", ctx)


def panel_logout_view(request):
    """Déconnexion de la session administrateur."""
    logout(request)
    return redirect("panel_login")


@panel_permission_required("dashboard")
def panel_home(request):
    """Tableau de bord principal inspiré de Lolit Bijoux Atelier, adapté à FAN SAN Industrie."""
    ctx = _base_context(request)

    products_qs = Product.objects.select_related("category", "brand").all()
    categories_qs = Category.objects.annotate(
        total_items=Count("products"),
        active_items=Count("products", filter=Q(products__is_active=True)),
        featured_items=Count("products", filter=Q(products__is_featured=True)),
    ).order_by("order", "name")
    brands_qs = Brand.objects.annotate(total_items=Count("products")).order_by("name")
    partners_qs = Partner.objects.all()
    messages_qs = ContactMessage.objects.all()

    total_products = products_qs.count()
    active_products = products_qs.filter(is_active=True).count()
    inactive_products = total_products - active_products
    featured_products = products_qs.filter(is_featured=True).count()
    products_without_image = products_qs.filter(Q(cover_image="") | Q(cover_image__isnull=True)).count()

    total_categories = categories_qs.count()
    active_categories = categories_qs.filter(is_active=True).count()

    total_brands = brands_qs.count()

    total_partners = partners_qs.count()
    active_partners = partners_qs.filter(is_active=True).count()
    partners_by_type = {
        "distributeur": partners_qs.filter(category=PartnerCategory.DISTRIBUTOR).count(),
        "installateur": partners_qs.filter(category=PartnerCategory.INSTALLER).count(),
        "fournisseur": partners_qs.filter(category=PartnerCategory.SUPPLIER).count(),
        "client": partners_qs.filter(category=PartnerCategory.CLIENT).count(),
    }

    total_messages = messages_qs.count()
    unread_messages = messages_qs.filter(is_read=False).count()
    read_messages = total_messages - unread_messages

    # Nombre d'URLs indexées dans le sitemap dynamique
    sitemap_urls_count = 6 + active_categories + active_products

    ctx.update({
        "total_products": total_products,
        "active_products": active_products,
        "inactive_products": inactive_products,
        "featured_products": featured_products,
        "products_without_image": products_without_image,
        "total_categories": total_categories,
        "active_categories": active_categories,
        "total_brands": total_brands,
        "total_partners": total_partners,
        "active_partners": active_partners,
        "partners_by_type": partners_by_type,
        "total_messages": total_messages,
        "unread_messages": unread_messages,
        "read_messages": read_messages,
        "sitemap_urls_count": sitemap_urls_count,
        "categories_breakdown": categories_qs,
        "brands_breakdown": brands_qs,
        "recent_messages": messages_qs[:6],
        "recent_products": products_qs.order_by("-updated_at")[:6],
    })
    return render(request, "panel/home.html", ctx)


@panel_permission_required("products")
def panel_products(request):
    """Gestion complète du catalogue de produits avec filtres, recherche et actions rapides."""
    if request.method == "POST":
        action = request.POST.get("action")
        prod_id = request.POST.get("product_id")
        product = get_object_or_404(Product, pk=prod_id)

        if action == "toggle_active":
            product.is_active = not product.is_active
            product.save(update_fields=["is_active", "updated_at"])
            state = "activé et visible" if product.is_active else "masqué du site public"
            messages.success(request, f"Le produit « {product.name} » est désormais {state}.")
        elif action == "toggle_featured":
            product.is_featured = not product.is_featured
            product.save(update_fields=["is_featured", "updated_at"])
            state = "ajouté à la vitrine d'accueil" if product.is_featured else "retiré de la vitrine d'accueil"
            messages.success(request, f"Le produit « {product.name} » a été {state}.")
        elif action == "delete":
            name = product.name
            product.delete()
            messages.success(request, f"Le produit « {name} » a été supprimé définitivement.")
        elif action == "update_photo":
            if request.POST.get("remove_photo") == "1":
                product.cover_image = None
                product.save(update_fields=["cover_image", "updated_at"])
                messages.success(request, f"Photo retirée pour « {product.name} ».")
            elif "cover_image" in request.FILES:
                product.cover_image = request.FILES["cover_image"]
                product.save(update_fields=["cover_image", "updated_at"])
                messages.success(request, f"Photo principale mise à jour pour « {product.name} ».")
            elif request.POST.get("cms_media_id"):
                media_id = request.POST.get("cms_media_id")
                media_item = CMSMedia.objects.filter(pk=media_id).first()
                if media_item and media_item.file:
                    product.cover_image = media_item.file.name
                    product.save(update_fields=["cover_image", "updated_at"])
                    messages.success(request, f"Photo issue de la médiathèque assignée à « {product.name} ».")
        return redirect(request.get_full_path())

    q = (request.GET.get("q") or "").strip()
    cat_slug = (request.GET.get("category") or "").strip()
    brand_slug = (request.GET.get("brand") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()

    products_qs = Product.objects.select_related("category", "brand").prefetch_related("gallery_images").all()

    if q:
        products_qs = products_qs.filter(
            Q(name__icontains=q)
            | Q(reference__icontains=q)
            | Q(short_description__icontains=q)
            | Q(description__icontains=q)
            | Q(specifications__icontains=q)
        )
    if cat_slug:
        products_qs = products_qs.filter(category__slug=cat_slug)
    if brand_slug:
        products_qs = products_qs.filter(brand__slug=brand_slug)
    if status_filter == "active":
        products_qs = products_qs.filter(is_active=True)
    elif status_filter == "inactive":
        products_qs = products_qs.filter(is_active=False)
    elif status_filter == "featured":
        products_qs = products_qs.filter(is_featured=True)

    total_count = products_qs.count()
    from django.core.paginator import Paginator
    paginator = Paginator(products_qs, 25)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    elided_pages = paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1) if paginator.num_pages > 1 else []

    ctx = _base_context(request)
    ctx.update({
        "products": page_obj,
        "page_obj": page_obj,
        "elided_pages": elided_pages,
        "total_count": total_count,
        "categories": Category.objects.all(),
        "brands": Brand.objects.all(),
        "cms_medias": CMSMedia.objects.all()[:24],
        "q": q,
        "cat_slug": cat_slug,
        "brand_slug": brand_slug,
        "status_filter": status_filter,
    })
    return render(request, "panel/products.html", ctx)


@panel_permission_required("products")
def panel_product_create(request):
    """Formulaire ergonomique en étapes pour créer un nouveau produit industriel."""
    categories = Category.objects.all()
    brands = Brand.objects.all()
    errors = []

    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        category_id = request.POST.get("category")
        brand_id = request.POST.get("brand")
        new_brand_name = (request.POST.get("new_brand_name") or "").strip()
        reference = (request.POST.get("reference") or "").strip()
        custom_slug = (request.POST.get("slug") or "").strip()
        short_description = (request.POST.get("short_description") or "").strip()
        description = (request.POST.get("description") or "").strip()
        specifications = (request.POST.get("specifications") or "").strip()
        is_active = request.POST.get("is_active") == "on"
        is_featured = request.POST.get("is_featured") == "on"

        # Combinaison des lignes dynamiques de spécifications si fournies
        spec_keys = request.POST.getlist("spec_key[]")
        spec_vals = request.POST.getlist("spec_val[]")
        built_specs = []
        for k, v in zip(spec_keys, spec_vals):
            k_clean = k.strip()
            v_clean = v.strip()
            if k_clean and v_clean:
                built_specs.append(f"{k_clean} : {v_clean}")
            elif k_clean:
                built_specs.append(k_clean)
        if built_specs and not specifications:
            specifications = "\n".join(built_specs)

        if not name:
            errors.append("Veuillez saisir le nom du produit.")
        if not category_id:
            errors.append("Veuillez sélectionner une catégorie pour ce produit.")

        category_obj = Category.objects.filter(pk=category_id).first() if category_id else None
        if category_id and not category_obj:
            errors.append("La catégorie sélectionnée est introuvable.")

        if not errors:
            brand_obj = None
            if new_brand_name:
                brand_obj, _ = Brand.objects.get_or_create(
                    name=new_brand_name,
                    defaults={"slug": _unique_slug(Brand, new_brand_name, max_length=100)},
                )
            elif brand_id:
                brand_obj = Brand.objects.filter(pk=brand_id).first()

            slug = _unique_slug(Product, custom_slug or name, max_length=180)
            product = Product(
                category=category_obj,
                brand=brand_obj,
                name=name,
                slug=slug,
                reference=reference,
                short_description=short_description,
                description=description,
                specifications=specifications,
                is_active=is_active,
                is_featured=is_featured,
            )
            if "cover_image" in request.FILES:
                product.cover_image = request.FILES["cover_image"]
            product.save()

            # Gestion des images de galerie additionnelles
            captions = request.POST.getlist("gallery_caption[]")
            orders = request.POST.getlist("gallery_order[]")
            for idx in range(len(captions)):
                file_key = f"gallery_photo_{idx}"
                if file_key in request.FILES:
                    try:
                        order_val = int(orders[idx]) if idx < len(orders) else idx + 1
                    except ValueError:
                        order_val = idx + 1
                    ProductImage.objects.create(
                        product=product,
                        image=request.FILES[file_key],
                        caption=captions[idx].strip(),
                        order=order_val,
                    )

            messages.success(request, f"Le produit « {product.name} » a été créé et publié avec succès.")
            return redirect("panel_product_edit", slug=product.slug)

    ctx = _base_context(request)
    ctx.update({
        "categories": categories,
        "brands": brands,
        "errors": errors,
    })
    return render(request, "panel/product_create.html", ctx)


@panel_permission_required("products")
def panel_product_edit(request, slug):
    """Modification complète d'un produit, de ses caractéristiques et de sa galerie photos."""
    product = get_object_or_404(Product, slug=slug)
    categories = Category.objects.all()
    brands = Brand.objects.all()

    if request.method == "POST":
        action = request.POST.get("action", "update_product")

        if action == "update_product":
            name = (request.POST.get("name") or "").strip()
            category_id = request.POST.get("category")
            brand_id = request.POST.get("brand")
            new_brand_name = (request.POST.get("new_brand_name") or "").strip()
            reference = (request.POST.get("reference") or "").strip()
            custom_slug = (request.POST.get("slug") or "").strip()
            short_description = (request.POST.get("short_description") or "").strip()
            description = (request.POST.get("description") or "").strip()
            specifications = (request.POST.get("specifications") or "").strip()

            if name:
                product.name = name
            if category_id:
                cat = Category.objects.filter(pk=category_id).first()
                if cat:
                    product.category = cat

            if new_brand_name:
                brand_obj, _ = Brand.objects.get_or_create(
                    name=new_brand_name,
                    defaults={"slug": _unique_slug(Brand, new_brand_name, max_length=100)},
                )
                product.brand = brand_obj
            elif brand_id:
                product.brand = Brand.objects.filter(pk=brand_id).first()
            else:
                product.brand = None

            if custom_slug and custom_slug != product.slug:
                product.slug = _unique_slug(Product, custom_slug, instance_pk=product.pk, max_length=180)

            product.reference = reference
            product.short_description = short_description
            product.description = description
            product.specifications = specifications
            product.is_active = request.POST.get("is_active") == "on"
            product.is_featured = request.POST.get("is_featured") == "on"

            if request.POST.get("remove_cover") == "1":
                product.cover_image = None
            elif "cover_image" in request.FILES:
                product.cover_image = request.FILES["cover_image"]
            elif request.POST.get("cms_media_id"):
                media_id = request.POST.get("cms_media_id")
                media_item = CMSMedia.objects.filter(pk=media_id).first()
                if media_item and media_item.file:
                    product.cover_image = media_item.file.name

            product.save()
            messages.success(request, f"Les modifications sur « {product.name} » ont été enregistrées.")
            return redirect("panel_product_edit", slug=product.slug)

        elif action == "add_gallery_image":
            if "gallery_image" in request.FILES:
                caption = (request.POST.get("caption") or "").strip()
                try:
                    order = int(request.POST.get("order") or 0)
                except ValueError:
                    order = 0
                ProductImage.objects.create(
                    product=product,
                    image=request.FILES["gallery_image"],
                    caption=caption,
                    order=order,
                )
                messages.success(request, "Nouvelle photo ajoutée à la galerie du produit.")
            else:
                messages.error(request, "Veuillez sélectionner un fichier image à téléverser.")
            return redirect("panel_product_edit", slug=product.slug)

        elif action == "delete_gallery_image":
            img_id = request.POST.get("image_id")
            img_obj = ProductImage.objects.filter(pk=img_id, product=product).first()
            if img_obj:
                img_obj.delete()
                messages.success(request, "Photo retirée de la galerie.")
            return redirect("panel_product_edit", slug=product.slug)

    ctx = _base_context(request)
    ctx.update({
        "product": product,
        "categories": categories,
        "brands": brands,
        "cms_medias": CMSMedia.objects.all(),
        "gallery_images": product.gallery_images.all(),
    })
    return render(request, "panel/product_edit.html", ctx)


@panel_permission_required("products")
def panel_product_delete(request, slug):
    """Suppression définitive d'un produit."""
    product = get_object_or_404(Product, slug=slug)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f"Le produit « {name} » a été supprimé définitivement du catalogue.")
        return redirect("panel_products")
    return redirect("panel_product_edit", slug=product.slug)


@panel_permission_required("vitrine")
def panel_vitrine(request):
    """Sélection des produits mis en avant sur la page d'accueil (inspiré du Diaporama Lolit Bijoux)."""
    if request.method == "POST":
        prod_id = request.POST.get("product_id")
        product = get_object_or_404(Product, pk=prod_id)
        product.is_featured = not product.is_featured
        product.save(update_fields=["is_featured", "updated_at"])
        status_txt = "mis en avant sur l'accueil" if product.is_featured else "retiré de la vitrine d'accueil"
        messages.success(request, f"« {product.name} » est désormais {status_txt}.")
        return redirect("panel_vitrine")

    products = Product.objects.select_related("category", "brand").order_by("-is_featured", "category__order", "name")
    featured_products = [p for p in products if p.is_featured]

    ctx = _base_context(request)
    ctx.update({
        "products": products,
        "featured_products": featured_products,
    })
    return render(request, "panel/vitrine.html", ctx)


@panel_permission_required("categories")
def panel_categories(request):
    """Gestion des familles et catégories de produits (Création, Modification modale, Activation, Suppression)."""
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "create":
            name = (request.POST.get("name") or "").strip()
            short_description = (request.POST.get("short_description") or "").strip()
            description = (request.POST.get("description") or "").strip()
            custom_slug = (request.POST.get("slug") or "").strip()
            try:
                order = int(request.POST.get("order") or 0)
            except ValueError:
                order = 0
            is_active = request.POST.get("is_active", "on") == "on"

            if name:
                slug = _unique_slug(Category, custom_slug or name, max_length=140)
                cat = Category(
                    name=name,
                    slug=slug,
                    short_description=short_description,
                    description=description,
                    order=order,
                    is_active=is_active,
                )
                if "image" in request.FILES:
                    cat.image = request.FILES["image"]
                cat.save()
                messages.success(request, f"La catégorie « {cat.name} » a été créée avec succès.")
            else:
                messages.error(request, "Veuillez indiquer le nom de la catégorie.")

        elif action == "update":
            cat_id = request.POST.get("id")
            cat = get_object_or_404(Category, pk=cat_id)
            name = (request.POST.get("name") or "").strip()
            short_description = (request.POST.get("short_description") or "").strip()
            description = (request.POST.get("description") or "").strip()
            custom_slug = (request.POST.get("slug") or "").strip()
            try:
                order = int(request.POST.get("order") or 0)
            except ValueError:
                order = cat.order

            if name:
                cat.name = name
            if custom_slug and custom_slug != cat.slug:
                cat.slug = _unique_slug(Category, custom_slug, instance_pk=cat.pk, max_length=140)
            cat.short_description = short_description
            cat.description = description
            cat.order = order
            if "image" in request.FILES:
                cat.image = request.FILES["image"]
            cat.save()
            messages.success(request, f"La catégorie « {cat.name} » a été mise à jour.")

        elif action == "toggle":
            cat_id = request.POST.get("id")
            cat = get_object_or_404(Category, pk=cat_id)
            cat.is_active = not cat.is_active
            cat.save(update_fields=["is_active"])
            state = "activée" if cat.is_active else "désactivée"
            messages.success(request, f"La catégorie « {cat.name} » a été {state}.")

        elif action == "delete":
            cat_id = request.POST.get("id")
            cat = get_object_or_404(Category, pk=cat_id)
            if cat.products.exists():
                messages.error(
                    request,
                    f"Impossible de supprimer « {cat.name} » car elle contient {cat.products.count()} produit(s). Veuillez d'abord réassigner ou supprimer ces produits.",
                )
            else:
                name = cat.name
                cat.delete()
                messages.success(request, f"La catégorie « {name} » a été supprimée.")

        return redirect("panel_categories")

    categories = Category.objects.annotate(
        product_count=Count("products"),
        active_product_count=Count("products", filter=Q(products__is_active=True)),
    ).order_by("order", "name")

    ctx = _base_context(request)
    ctx["categories"] = categories
    return render(request, "panel/categories.html", ctx)


@panel_permission_required("brands")
def panel_brands(request):
    """Gestion des marques industrielles associées aux produits (ex: Makel, FAN SAN)."""
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "create":
            name = (request.POST.get("name") or "").strip()
            description = (request.POST.get("description") or "").strip()
            custom_slug = (request.POST.get("slug") or "").strip()
            if name:
                slug = _unique_slug(Brand, custom_slug or name, max_length=100)
                brand = Brand(name=name, slug=slug, description=description)
                if "logo" in request.FILES:
                    brand.logo = request.FILES["logo"]
                brand.save()
                messages.success(request, f"La marque « {brand.name} » a été ajoutée.")
            else:
                messages.error(request, "Le nom de la marque est obligatoire.")

        elif action == "update":
            brand_id = request.POST.get("id")
            brand = get_object_or_404(Brand, pk=brand_id)
            name = (request.POST.get("name") or "").strip()
            description = (request.POST.get("description") or "").strip()
            custom_slug = (request.POST.get("slug") or "").strip()
            if name:
                brand.name = name
            if custom_slug and custom_slug != brand.slug:
                brand.slug = _unique_slug(Brand, custom_slug, instance_pk=brand.pk, max_length=100)
            brand.description = description
            if "logo" in request.FILES:
                brand.logo = request.FILES["logo"]
            brand.save()
            messages.success(request, f"La marque « {brand.name} » a été mise à jour.")

        elif action == "delete":
            brand_id = request.POST.get("id")
            brand = get_object_or_404(Brand, pk=brand_id)
            name = brand.name
            brand.delete()
            messages.success(request, f"La marque « {name} » a été supprimée.")

        return redirect("panel_brands")

    brands = Brand.objects.annotate(product_count=Count("products")).order_by("name")
    ctx = _base_context(request)
    ctx["brands"] = brands
    return render(request, "panel/brands.html", ctx)


@panel_permission_required("partners")
def panel_partners(request):
    """Gestion complète du réseau de partenaires, distributeurs, installateurs et clients grands comptes."""
    if request.method == "POST":
        action = request.POST.get("action")

        if action in ("create", "update"):
            if action == "create":
                partner = Partner()
            else:
                partner = get_object_or_404(Partner, pk=request.POST.get("id"))

            name = (request.POST.get("name") or "").strip()
            category = request.POST.get("category") or PartnerCategory.DISTRIBUTOR
            city = (request.POST.get("city") or "").strip()
            country = (request.POST.get("country") or "Algérie").strip()
            website = (request.POST.get("website") or "").strip()
            description = (request.POST.get("description") or "").strip()
            try:
                order = int(request.POST.get("order") or 0)
            except ValueError:
                order = 0
            is_active = request.POST.get("is_active", "on") == "on"

            if not name:
                messages.error(request, "Le nom du partenaire est obligatoire.")
                return redirect("panel_partners")

            partner.name = name
            if action == "create" or not partner.slug:
                partner.slug = _unique_slug(Partner, name, instance_pk=partner.pk, max_length=160)
            partner.category = category
            partner.city = city
            partner.country = country
            partner.website = website
            partner.description = description
            partner.order = order
            partner.is_active = is_active
            if "logo" in request.FILES:
                partner.logo = request.FILES["logo"]
            partner.save()
            verb = "ajouté au réseau" if action == "create" else "mis à jour"
            messages.success(request, f"Le partenaire « {partner.name} » a été {verb}.")

        elif action == "toggle":
            partner = get_object_or_404(Partner, pk=request.POST.get("id"))
            partner.is_active = not partner.is_active
            partner.save(update_fields=["is_active"])
            state = "visible sur le site" if partner.is_active else "masqué"
            messages.success(request, f"Le partenaire « {partner.name} » est désormais {state}.")

        elif action == "delete":
            partner = get_object_or_404(Partner, pk=request.POST.get("id"))
            name = partner.name
            partner.delete()
            messages.success(request, f"Le partenaire « {name} » a été supprimé.")

        return redirect("panel_partners")

    cat_filter = (request.GET.get("type") or "").strip()
    partners_qs = Partner.objects.all()
    if cat_filter:
        partners_qs = partners_qs.filter(category=cat_filter)

    all_partners = Partner.objects.all()
    counts = {
        "all": all_partners.count(),
        "distributeur": all_partners.filter(category=PartnerCategory.DISTRIBUTOR).count(),
        "installateur": all_partners.filter(category=PartnerCategory.INSTALLER).count(),
        "fournisseur": all_partners.filter(category=PartnerCategory.SUPPLIER).count(),
        "client": all_partners.filter(category=PartnerCategory.CLIENT).count(),
    }

    ctx = _base_context(request)
    ctx.update({
        "partners": partners_qs,
        "partner_choices": PartnerCategory.choices,
        "cat_filter": cat_filter,
        "counts": counts,
    })
    return render(request, "panel/partners.html", ctx)


@panel_permission_required("messages")
def panel_messages(request):
    """Gestion des messages de contact et demandes de devis reçus depuis le site public."""
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "mark_all_read":
            ContactMessage.objects.filter(is_read=False).update(is_read=True)
            messages.success(request, "Tous les messages ont été marqués comme lus.")
        elif action == "toggle_read":
            msg = get_object_or_404(ContactMessage, pk=request.POST.get("id"))
            msg.is_read = not msg.is_read
            msg.save(update_fields=["is_read"])
            messages.success(request, f"Statut du message de {msg.name} mis à jour.")
        return redirect(request.get_full_path())

    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()

    all_msgs = ContactMessage.objects.all()
    counts = {
        "all": all_msgs.count(),
        "new": all_msgs.filter(is_read=False).count(),
        "read": all_msgs.filter(is_read=True).count(),
    }

    msgs_qs = all_msgs
    if q:
        msgs_qs = msgs_qs.filter(
            Q(name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(company__icontains=q)
            | Q(subject__icontains=q)
            | Q(message__icontains=q)
        )
    if status == "new":
        msgs_qs = msgs_qs.filter(is_read=False)
    elif status == "read":
        msgs_qs = msgs_qs.filter(is_read=True)

    ctx = _base_context(request)
    ctx.update({
        "messages_list": msgs_qs,
        "counts": counts,
        "q": q,
        "status": status,
    })
    return render(request, "panel/messages.html", ctx)


@panel_permission_required("messages")
def panel_message_detail(request, pk):
    """Lecture détaillée d'une demande de devis / contact et réponse directe par e-mail."""
    msg = get_object_or_404(ContactMessage, pk=pk)

    if not msg.is_read and request.method == "GET":
        msg.is_read = True
        msg.save(update_fields=["is_read"])

    if request.method == "POST":
        action = request.POST.get("action", "reply")
        if action == "toggle_read":
            msg.is_read = not msg.is_read
            msg.save(update_fields=["is_read"])
            messages.success(request, "Statut de lecture mis à jour.")
            return redirect("panel_message_detail", pk=msg.pk)

        elif action == "reply":
            reply_subject = (request.POST.get("reply_subject") or f"RE: {msg.subject or 'Votre demande auprès de FAN SAN Industrie'}").strip()
            reply_body = (request.POST.get("reply_body") or "").strip()
            if reply_body:
                site_cfg = SiteSettings.load()
                from_email = site_cfg.email or getattr(settings, "DEFAULT_FROM_EMAIL", "contact@fansan-industrie.com")
                try:
                    send_mail(
                        subject=reply_subject,
                        message=reply_body,
                        from_email=from_email,
                        recipient_list=[msg.email],
                        fail_silently=False,
                    )
                    msg.is_read = True
                    msg.save(update_fields=["is_read"])
                    messages.success(request, f"Votre réponse a bien été envoyée à {msg.email}.")
                except Exception as exc:
                    messages.warning(
                        request,
                        f"Réponse enregistrée localement (serveur SMTP non configuré : {exc}). Vous pouvez également utiliser le bouton d'envoi direct via votre client mail.",
                    )
            else:
                messages.error(request, "Veuillez rédiger un message de réponse.")
            return redirect("panel_message_detail", pk=msg.pk)

    ctx = _base_context(request)
    ctx["msg"] = msg
    return render(request, "panel/message_detail.html", ctx)


@panel_permission_required("messages")
def panel_message_delete(request, pk):
    """Suppression d'un message de contact."""
    msg = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST":
        sender = msg.name
        msg.delete()
        messages.success(request, f"Le message de « {sender} » a été supprimé.")
    return redirect("panel_messages")


@panel_permission_required("team")
def panel_team(request):
    """Gestion des comptes administrateurs, de l'équipe et des permissions."""
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "create_account":
            username = (request.POST.get("username") or "").strip()
            email = (request.POST.get("email") or "").strip()
            first_name = (request.POST.get("first_name") or "").strip()
            last_name = (request.POST.get("last_name") or "").strip()
            password = (request.POST.get("password") or "").strip()
            role = request.POST.get("role") or "staff"

            if not username or not password:
                messages.error(request, "L'identifiant et le mot de passe sont obligatoires.")
            elif User.objects.filter(username__iexact=username).exists():
                messages.error(request, f"L'identifiant « {username} » est déjà utilisé.")
            else:
                new_user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
                new_user.is_staff = True
                new_user.is_superuser = role == "superadmin"
                new_user.save()

                access = get_user_panel_access(new_user)
                for item in PAGE_PERMISSIONS_SCHEMA:
                    code = item["code"]
                    if role == "superadmin":
                        setattr(access, f"can_{code}", True)
                    else:
                        setattr(access, f"can_{code}", request.POST.get(f"perm_{code}") == "on")
                access.save()
                messages.success(request, f"Le compte administrateur « {username} » a été créé avec ses accès personnalisés.")

        elif action == "update_account":
            user_id = request.POST.get("user_id")
            target = get_object_or_404(User, pk=user_id)
            target.first_name = (request.POST.get("first_name") or "").strip()
            target.last_name = (request.POST.get("last_name") or "").strip()
            target.email = (request.POST.get("email") or "").strip()
            role = request.POST.get("role") or "staff"
            target.is_staff = True
            if target != request.user:
                target.is_superuser = role == "superadmin"
                target.is_active = request.POST.get("is_active", "on") == "on"

            new_pass = (request.POST.get("new_password") or "").strip()
            if new_pass:
                target.set_password(new_pass)
                if target == request.user:
                    update_session_auth_hash(request, target)
            target.save()

            access = get_user_panel_access(target)
            for item in PAGE_PERMISSIONS_SCHEMA:
                code = item["code"]
                if role == "superadmin" or target.is_superuser:
                    setattr(access, f"can_{code}", True)
                else:
                    setattr(access, f"can_{code}", request.POST.get(f"perm_{code}") == "on")
            access.save()
            messages.success(request, f"Les permissions et informations de « {target.username} » ont été mises à jour avec succès.")

        elif action == "delete_account":
            user_id = request.POST.get("user_id")
            target = get_object_or_404(User, pk=user_id)
            if target == request.user:
                messages.error(request, "Vous ne pouvez pas supprimer votre propre compte en cours de session.")
            else:
                uname = target.username
                target.delete()
                messages.success(request, f"Le compte « {uname} » a été révoqué et supprimé.")

        return redirect("panel_team")

    q = (request.GET.get("q") or "").strip()
    users_qs = User.objects.all().order_by("-is_superuser", "-is_staff", "username")
    if q:
        users_qs = users_qs.filter(
            Q(username__icontains=q)
            | Q(email__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )

    user_list = []
    user_perms_map = {}
    for u in users_qs:
        u.access = get_user_panel_access(u)
        user_list.append(u)
        user_perms_map[str(u.id)] = {
            item["code"]: (True if u.is_superuser else getattr(u.access, f"can_{item['code']}", False))
            for item in PAGE_PERMISSIONS_SCHEMA
        }

    all_users = User.objects.all()
    stats = {
        "total": all_users.count(),
        "superadmins": all_users.filter(is_superuser=True).count(),
        "staff": all_users.filter(is_staff=True, is_superuser=False).count(),
        "active": all_users.filter(is_active=True).count(),
    }

    ctx = _base_context(request)
    ctx.update({
        "users": user_list,
        "stats": stats,
        "q": q,
        "user_perms_json": json.dumps(user_perms_map),
        "permissions_schema": PAGE_PERMISSIONS_SCHEMA,
    })
    return render(request, "panel/team.html", ctx)


@panel_login_required
def panel_profil(request):
    """Gestion du profil personnel de l'administrateur connecté et changement de mot de passe."""
    user = request.user

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "update_profile":
            username = (request.POST.get("username") or "").strip()
            first_name = (request.POST.get("first_name") or "").strip()
            last_name = (request.POST.get("last_name") or "").strip()
            email = (request.POST.get("email") or "").strip()

            if username and username != user.username:
                if User.objects.filter(username__iexact=username).exclude(pk=user.pk).exists():
                    messages.error(request, f"L'identifiant « {username} » est déjà pris.")
                    return redirect("panel_profil")
                user.username = username

            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.save()
            messages.success(request, "Vos informations de profil ont été mises à jour.")

        elif action == "change_password":
            new_password = request.POST.get("new_password") or ""
            confirm_password = request.POST.get("confirm_password") or ""
            if len(new_password) < 6:
                messages.error(request, "Le nouveau mot de passe doit contenir au moins 6 caractères.")
            elif new_password != confirm_password:
                messages.error(request, "La confirmation du mot de passe ne correspond pas.")
            else:
                user.set_password(new_password)
                user.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Votre mot de passe administrateur a été modifié avec succès.")

        return redirect("panel_profil")

    ctx = _base_context(request)
    return render(request, "panel/profil.html", ctx)


@panel_permission_required("settings")
def panel_settings(request):
    """Réglages généraux de l'entreprise et du site public FAN SAN Industrie."""
    cfg = SiteSettings.load()

    if request.method == "POST":
        # Identité & Entreprise
        cfg.company_name = (request.POST.get("company_name") or "SARL FAN SAN Industrie").strip()
        cfg.short_name = (request.POST.get("short_name") or "FAN SAN INDUSTRIE").strip()
        cfg.tagline = (request.POST.get("tagline") or "").strip()
        cfg.intro_text = (request.POST.get("intro_text") or "").strip()
        cfg.legal_info = (request.POST.get("legal_info") or "").strip()
        cfg.copyright_text = (request.POST.get("copyright_text") or "").strip()

        # Coordonnées & Horaires
        cfg.phone = (request.POST.get("phone") or "").strip()
        cfg.phone_secondary = (request.POST.get("phone_secondary") or "").strip()
        cfg.email = (request.POST.get("email") or "").strip()
        cfg.address = (request.POST.get("address") or "").strip()
        cfg.city = (request.POST.get("city") or "").strip()
        cfg.working_hours = (request.POST.get("working_hours") or "").strip()
        cfg.working_days_note = (request.POST.get("working_days_note") or "").strip()

        # Barre supérieure
        cfg.topbar_badge = (request.POST.get("topbar_badge") or "").strip()

        # Section Hero
        cfg.hero_badge = (request.POST.get("hero_badge") or "").strip()
        cfg.hero_title = (request.POST.get("hero_title") or "").strip()
        cfg.hero_title_accent = (request.POST.get("hero_title_accent") or "").strip()
        cfg.hero_description = (request.POST.get("hero_description") or "").strip()
        cfg.hero_cta_primary = (request.POST.get("hero_cta_primary") or "").strip()
        cfg.hero_cta_secondary = (request.POST.get("hero_cta_secondary") or "").strip()
        cfg.hero_caption_title = (request.POST.get("hero_caption_title") or "").strip()
        cfg.hero_caption_sub = (request.POST.get("hero_caption_sub") or "").strip()
        cfg.hero_caption_badge = (request.POST.get("hero_caption_badge") or "").strip()

        # Statistiques
        cfg.stat_1_val = (request.POST.get("stat_1_val") or "").strip()
        cfg.stat_1_label = (request.POST.get("stat_1_label") or "").strip()
        cfg.stat_2_val = (request.POST.get("stat_2_val") or "").strip()
        cfg.stat_2_label = (request.POST.get("stat_2_label") or "").strip()
        cfg.stat_3_val = (request.POST.get("stat_3_val") or "").strip()
        cfg.stat_3_label = (request.POST.get("stat_3_label") or "").strip()
        cfg.stat_4_val = (request.POST.get("stat_4_val") or "").strip()
        cfg.stat_4_label = (request.POST.get("stat_4_label") or "").strip()

        # Pôles d'expertise
        cfg.domains_tag = (request.POST.get("domains_tag") or "").strip()
        cfg.domains_title = (request.POST.get("domains_title") or "").strip()
        cfg.domains_subtitle = (request.POST.get("domains_subtitle") or "").strip()

        # Applications
        cfg.app_1_tab = (request.POST.get("app_1_tab") or "").strip()
        cfg.app_1_title = (request.POST.get("app_1_title") or "").strip()
        cfg.app_1_desc = (request.POST.get("app_1_desc") or "").strip()

        cfg.app_2_tab = (request.POST.get("app_2_tab") or "").strip()
        cfg.app_2_title = (request.POST.get("app_2_title") or "").strip()
        cfg.app_2_desc = (request.POST.get("app_2_desc") or "").strip()

        cfg.app_3_tab = (request.POST.get("app_3_tab") or "").strip()
        cfg.app_3_title = (request.POST.get("app_3_title") or "").strip()
        cfg.app_3_desc = (request.POST.get("app_3_desc") or "").strip()

        cfg.app_4_tab = (request.POST.get("app_4_tab") or "").strip()
        cfg.app_4_title = (request.POST.get("app_4_title") or "").strip()
        cfg.app_4_desc = (request.POST.get("app_4_desc") or "").strip()

        # Engagements
        cfg.commitments_tag = (request.POST.get("commitments_tag") or "").strip()
        cfg.commitments_title = (request.POST.get("commitments_title") or "").strip()
        cfg.commitments_subtitle = (request.POST.get("commitments_subtitle") or "").strip()

        # Appel à l'action / Devis
        cfg.cta_title = (request.POST.get("cta_title") or "").strip()
        cfg.cta_subtitle = (request.POST.get("cta_subtitle") or "").strip()
        cfg.cta_btn_text = (request.POST.get("cta_btn_text") or "").strip()

        # Page À propos
        cfg.about_tag = (request.POST.get("about_tag") or "").strip()
        cfg.about_title = (request.POST.get("about_title") or "").strip()
        cfg.about_lead = (request.POST.get("about_lead") or "").strip()
        cfg.about_team_title = (request.POST.get("about_team_title") or "").strip()
        cfg.about_team_text = (request.POST.get("about_team_text") or "").strip()

        # Pied de page & Certifications
        cfg.footer_certifications = (request.POST.get("footer_certifications") or "").strip()

        # Réseaux sociaux
        cfg.facebook_url = (request.POST.get("facebook_url") or "").strip()
        cfg.linkedin_url = (request.POST.get("linkedin_url") or "").strip()
        cfg.youtube_url = (request.POST.get("youtube_url") or "").strip()

        cfg.save()
        messages.success(request, "Tous les paramètres et contenus du site ont été mis à jour avec succès.")
        return redirect("panel_settings")

    ctx = _base_context(request)
    ctx["cfg"] = cfg
    return render(request, "panel/settings.html", ctx)


# ==============================================================================
# CMS COMPLET & CONSTRUCTEUR VISUEL GRAPESJS
# ==============================================================================

def _get_cms_starter_content(template_key):
    """Retourne un modèle HTML/CSS de départ compatible avec le design FAN SAN."""
    if template_key == "industrial_landing":
        html = """
<section class="hero-industrial" style="padding: 80px 0;">
  <div class="container">
    <div style="max-width: 760px;">
      <div class="hero-badge">
        <span class="live-pulse"></span>
        <span>NOUVELLE GAMME INDUSTRIELLE &bull; FAN SAN</span>
      </div>
      <h1>Solutions Techniques Haute Performance pour <span class="accent">l'Industrie Algérienne</span></h1>
      <p class="lede">Présentation détaillée de vos équipements, études aérauliques ou gammes de protection électrique modulaire.</p>
      <div class="hero-actions">
        <a href="/catalogue/" class="btn btn-primary"><span>Découvrir le Catalogue</span></a>
        <a href="/contact/" class="btn btn-outline-white"><span>Demander un Chiffrage</span></a>
      </div>
    </div>
  </div>
</section>
<section class="section">
  <div class="container">
    <div class="section-head">
      <div class="section-head-title">
        <span class="section-tag">POINTS CLÉS &amp; INGÉNIERIE</span>
        <h2>Une conception rigoureuse conforme aux normes européennes</h2>
        <p>Modifiez ce texte et glissez-déposez des blocs supplémentaires depuis le panneau de gauche.</p>
      </div>
    </div>
    <div class="domains-grid">
      <div class="domain-box">
        <span class="domain-index">01 &bull; PERFORMANCE</span>
        <h3>Débits Massifs Certifiés</h3>
        <p>Équipements testés sur banc d'équilibrage dynamique G2.5 avec turbines en acier galvanisé à chaud.</p>
      </div>
      <div class="domain-box" style="border-top-color:var(--blue)">
        <span class="domain-index" style="color:var(--blue)">02 &bull; PROTECTION MAKEL</span>
        <h3>Appareillage Modulaire IP65</h3>
        <p>Coffrets étanches, disjoncteurs C60 et interrupteurs différentiels certifiés pour vos ateliers.</p>
      </div>
      <div class="domain-box" style="border-top-color:var(--danger)">
        <span class="domain-index" style="color:var(--danger)">03 &bull; SÉCURITÉ F400 120</span>
        <h3>Désenfumage Homologué</h3>
        <p>Tenue garantie à 400°C pendant 2 heures pour tous bâtiments tertiaires, hôpitaux et ERP.</p>
      </div>
    </div>
  </div>
</section>
<div class="cta-band">
  <div class="container">
    <div class="cta-inner">
      <div class="cta-copy">
        <h2>Besoin d'une étude sur plans ou d'un devis personnalisé ?</h2>
        <p>Nos ingénieurs vous répondent sous 48 heures pour dimensionner votre projet.</p>
      </div>
      <div>
        <a href="/contact/" class="btn btn-primary"><span>Contacter le Bureau d'Études</span></a>
      </div>
    </div>
  </div>
</div>
"""
        return html.strip(), ""

    elif template_key == "technical_norm":
        html = """
<section class="section">
  <div class="container">
    <div style="max-width: 820px; margin-bottom: 2.5rem;">
      <span class="section-tag">DOSSIER TECHNIQUE &amp; CONFORMITÉ</span>
      <h1>Spécifications Normatives &amp; Homologations Industrielles</h1>
      <p class="lede">Document de référence destiné aux bureaux d'études techniques (BET), architectes et maîtres d'ouvrage en Algérie.</p>
    </div>
    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 2rem; align-items: center; margin-bottom: 3rem;">
      <div style="border-radius: 12px; overflow: hidden; border: 1px solid #E2E5EB;">
        <img src="/static/img/placeholder.svg" alt="Contrôle qualité FAN SAN" style="width:100%; display:block;">
      </div>
      <div>
        <h3>Tests en usine &amp; Traçabilité</h3>
        <p>Chaque machine produite subit une batterie d'essais : équilibrage rotor, mesure d'isolement diélectrique et contrôle du niveau acoustique.</p>
        <ul class="domain-features" style="margin-top: 1rem;">
          <li><span>Certification F400 120 selon norme EN 12101-3</span></li>
          <li><span>Classement IP55 à IP65 pour environnements poussiéreux ou humides</span></li>
          <li><span>Acier galvanisé à chaud Z275 avec peinture époxy polyester</span></li>
        </ul>
      </div>
    </div>
    <div style="background:#FFFFFF; border:1px solid #E2E5EB; border-radius:10px; padding:24px;">
      <h3 style="margin-bottom:16px;">Tableau Récapitulatif des Standards</h3>
      <table style="width:100%; border-collapse:collapse; font-size:0.95rem;">
        <thead>
          <tr style="background:#F8F9FA; text-align:left; border-bottom:2px solid #E2E5EB;">
            <th style="padding:12px;">Paramètre Technique</th>
            <th style="padding:12px;">Norme Applicable</th>
            <th style="padding:12px;">Performance Garantie</th>
          </tr>
        </thead>
        <tbody>
          <tr style="border-bottom:1px solid #ECEEF2;">
            <td style="padding:12px; font-weight:600;">Tenue Feu &amp; Fumées</td>
            <td style="padding:12px;">EN 12101-3</td>
            <td style="padding:12px; color:#F47421; font-weight:700;">400°C pendant 120 minutes</td>
          </tr>
          <tr style="border-bottom:1px solid #ECEEF2;">
            <td style="padding:12px; font-weight:600;">Équilibrage Rotors</td>
            <td style="padding:12px;">ISO 1940-1</td>
            <td style="padding:12px;">Classe de qualité G2.5 / G6.3</td>
          </tr>
          <tr>
            <td style="padding:12px; font-weight:600;">Protection Électrique</td>
            <td style="padding:12px;">CEI 60898 / EN 61008</td>
            <td style="padding:12px;">Pouvoir de coupure 6 kA à 10 kA</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</section>
"""
        return html.strip(), ""

    # Default blank container
    html = """
<section class="section" style="padding: 64px 0;">
  <div class="container">
    <span class="section-tag">NOUVELLE PAGE CMS</span>
    <h1>Titre de votre nouvelle page</h1>
    <p class="lede">Glissez et déposez des sections industrielles ou des colonnes depuis la barre latérale gauche pour construire votre page sur mesure.</p>
  </div>
</section>
"""
    return html.strip(), ""


@panel_login_required
def panel_cms_list(request):
    """Redirection de courtoisie vers la médiathèque CMS."""
    return redirect("panel_cms_media")


@panel_login_required
def panel_cms_create(request):
    """Création d'une nouvelle page CMS avec choix de gabarit et ouverture immédiate dans GrapesJS."""
    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        custom_slug = (request.POST.get("slug") or "").strip()
        meta_description = (request.POST.get("meta_description") or "").strip()
        layout_mode = request.POST.get("layout_mode") or "site_layout"
        starter_key = request.POST.get("starter_template") or "industrial_landing"
        is_published = request.POST.get("is_published") == "on"
        show_in_nav = request.POST.get("show_in_nav") == "on"
        show_in_footer = request.POST.get("show_in_footer") == "on"

        if not title:
            messages.error(request, "Veuillez saisir un titre pour la page CMS.")
            return redirect("panel_cms_list")

        slug = _unique_slug(CMSPage, custom_slug or title, max_length=180)
        html_init, css_init = _get_cms_starter_content(starter_key)

        page = CMSPage.objects.create(
            title=title,
            slug=slug,
            meta_description=meta_description,
            layout_mode=layout_mode,
            html_content=html_init,
            css_content=css_init,
            is_published=is_published,
            show_in_nav=show_in_nav,
            show_in_footer=show_in_footer,
        )
        messages.success(request, f"Page « {page.title} » créée. Ouverture du studio visuel GrapesJS.")
        return redirect("panel_cms_builder", pk=page.pk)

    return redirect("panel_cms_list")


@panel_login_required
def panel_cms_builder(request, pk):
    """Studio constructeur de page visuel complet GrapesJS (Plein écran)."""
    page = get_object_or_404(CMSPage, pk=pk)

    # Préchargement de tous les médias disponibles pour l'Asset Manager GrapesJS
    assets = [
        {"src": "/static/img/placeholder.svg", "name": "Extracteur Industriel Hero"},
        {"src": "/static/img/placeholder.svg", "name": "Équipe Techniciens Usine"},
        {"src": "/static/img/placeholder.svg", "name": "Logo Officiel FAN SAN"},
    ]
    for m in CMSMedia.objects.all()[:60]:
        assets.append({"src": m.file.url, "name": m.title or m.file.name})
    for p in Product.objects.filter(cover_image__isnull=False).exclude(cover_image="")[:30]:
        assets.append({"src": p.cover_image.url, "name": f"Produit : {p.name}"})

    ctx = _base_context(request)
    ctx.update({
        "page": page,
        "assets_json": json.dumps(assets),
    })
    return render(request, "panel/cms_builder.html", ctx)


@panel_login_required
@require_POST
def panel_cms_save_api(request, pk):
    """Endpoint API AJAX enregistrant le HTML, le CSS et l'arbre JSON GrapesJS d'une page."""
    page = get_object_or_404(CMSPage, pk=pk)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Payload JSON invalide"}, status=400)

    page.html_content = payload.get("html", "")
    page.css_content = payload.get("css", "")
    if "projectData" in payload:
        page.gjs_data = json.dumps(payload["projectData"])
    if "is_published" in payload:
        page.is_published = bool(payload["is_published"])

    page.save()
    return JsonResponse({
        "ok": True,
        "updated_at": page.updated_at.strftime("%H:%M:%S"),
        "public_url": f"https://fansan-industrie.com{page.get_absolute_url()}",
    })


@panel_login_required
@require_POST
def panel_cms_settings_api(request, pk):
    """Mise à jour rapide des métadonnées et options SEO/Navigation d'une page CMS depuis le studio."""
    page = get_object_or_404(CMSPage, pk=pk)
    title = (request.POST.get("title") or "").strip()
    custom_slug = (request.POST.get("slug") or "").strip()
    if title:
        page.title = title
    if custom_slug and custom_slug != page.slug:
        page.slug = _unique_slug(CMSPage, custom_slug, instance_pk=page.pk, max_length=180)
    page.meta_description = (request.POST.get("meta_description") or "").strip()
    page.layout_mode = request.POST.get("layout_mode") or "site_layout"
    page.is_published = request.POST.get("is_published") == "on"
    page.show_in_nav = request.POST.get("show_in_nav") == "on"
    page.show_in_footer = request.POST.get("show_in_footer") == "on"
    page.is_homepage = request.POST.get("is_homepage") == "on"
    try:
        page.nav_order = int(request.POST.get("nav_order") or 10)
    except ValueError:
        pass
    page.save()

    return JsonResponse({
        "ok": True,
        "title": page.title,
        "slug": page.slug,
        "is_published": page.is_published,
        "public_url": f"https://fansan-industrie.com{page.get_absolute_url()}",
    })


@panel_login_required
@require_POST
def panel_cms_duplicate(request, pk):
    """Duplique une page CMS existante avec tout son design GrapesJS."""
    orig = get_object_or_404(CMSPage, pk=pk)
    new_title = f"{orig.title} (Copie)"
    new_slug = _unique_slug(CMSPage, f"{orig.slug}-copie", max_length=180)
    copy_page = CMSPage.objects.create(
        title=new_title,
        slug=new_slug,
        meta_description=orig.meta_description,
        layout_mode=orig.layout_mode,
        html_content=orig.html_content,
        css_content=orig.css_content,
        gjs_data=orig.gjs_data,
        is_published=False,
        show_in_nav=False,
        show_in_footer=False,
        is_homepage=False,
        nav_order=orig.nav_order + 1,
    )
    messages.success(request, f"Page « {orig.title} » dupliquée en brouillon (« {copy_page.title} »).")
    return redirect("panel_cms_list")


@panel_login_required
@require_POST
def panel_cms_delete(request, pk):
    """Supprime définitivement une page CMS."""
    page = get_object_or_404(CMSPage, pk=pk)
    title = page.title
    page.delete()
    messages.success(request, f"La page CMS « {title} » a été supprimée.")
    return redirect("panel_cms_list")


@panel_permission_required("cms_media")
def panel_cms_media(request):
    """Médiathèque centrale pour les visuels utilisés dans le constructeur CMS."""
    if request.method == "POST" and "file" in request.FILES:
        f = request.FILES["file"]
        title = (request.POST.get("title") or f.name).strip()
        CMSMedia.objects.create(title=title, file=f)
        messages.success(request, f"Image « {title} » ajoutée à la médiathèque CMS.")
        return redirect("panel_cms_media")

    medias = CMSMedia.objects.all()
    ctx = _base_context(request)
    ctx["medias"] = medias
    return render(request, "panel/cms_media.html", ctx)


@panel_permission_required("cms_media")
@require_POST
def panel_cms_upload_asset(request):
    """Endpoint d'upload direct pour l'Asset Manager intégré dans GrapesJS."""
    uploaded_items = []
    # GrapesJS envoie habituellement sous 'files' ou 'files[]'
    files = request.FILES.getlist("files") or request.FILES.getlist("files[]")
    if not files and request.FILES:
        files = list(request.FILES.values())

    for f in files:
        media_obj = CMSMedia.objects.create(title=f.name, file=f)
        uploaded_items.append({
            "src": media_obj.file.url,
            "name": media_obj.title,
        })

    return JsonResponse({"data": uploaded_items})


@panel_permission_required("cms_media")
@require_POST
def panel_cms_delete_asset(request, pk):
    """Supprime un média de la bibliothèque CMS."""
    media_obj = get_object_or_404(CMSMedia, pk=pk)
    title = media_obj.title
    if media_obj.file:
        media_obj.file.delete(save=False)
    media_obj.delete()
    messages.success(request, f"Visuel « {title} » supprimé de la médiathèque.")
    return redirect("panel_cms_media")


