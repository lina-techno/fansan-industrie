from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404
from django.db.models import Count, Q

from .models import Category, Brand, Product


def category_list(request):
    categories = Category.objects.filter(is_active=True).annotate(
        prod_count=Count("products", filter=Q(products__is_active=True))
    )
    brands = Brand.objects.all()

    # Product query: all active products
    products_qs = Product.objects.filter(is_active=True).select_related("category", "brand")

    # Filter by category if specified
    cat_slug = (request.GET.get("category") or "").strip()
    selected_category = None
    if cat_slug:
        selected_category = categories.filter(slug=cat_slug).first()
        if selected_category:
            products_qs = products_qs.filter(category=selected_category)

    # Filter by brand if specified
    brand_slug = (request.GET.get("brand") or "").strip()
    selected_brand = None
    if brand_slug:
        selected_brand = brands.filter(slug=brand_slug).first()
        if selected_brand:
            products_qs = products_qs.filter(brand=selected_brand)

    # Search query
    q = (request.GET.get("q") or "").strip()
    if q:
        products_qs = products_qs.filter(models_q(q))

    # Order by numerical sequence
    products_qs = products_qs.order_by("id")

    total_products = Product.objects.filter(is_active=True).count()
    filtered_count = products_qs.count()

    # Pagination : 16 produits par page (idéal grille 4x4 / 2x8)
    paginator = Paginator(products_qs, 16)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    elided_pages = (
        paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1)
        if paginator.num_pages > 1
        else []
    )

    context = {
        "categories": categories,
        "brands": brands,
        "page_obj": page_obj,
        "elided_pages": elided_pages,
        "total_products": total_products,
        "filtered_count": filtered_count,
        "selected_category": selected_category,
        "selected_brand": selected_brand,
        "cat_slug": cat_slug,
        "brand_slug": brand_slug,
        "q": q,
    }
    return render(request, "catalog/category_list.html", context)


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    products_qs = category.products.filter(is_active=True).select_related("brand", "category")

    paginator = Paginator(products_qs, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.filter(is_active=True).annotate(
        prod_count=Count("products", filter=Q(products__is_active=True))
    )
    elided_pages = paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1) if paginator.num_pages > 1 else []

    context = {
        "category": category,
        "categories": categories,
        "page_obj": page_obj,
        "elided_pages": elided_pages,
    }
    return render(request, "catalog/category_detail.html", context)


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category", "brand"), slug=slug, is_active=True)
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .select_related("brand")
        .exclude(pk=product.pk)[:4]
    )
    context = {"product": product, "related_products": related_products}
    return render(request, "catalog/product_detail.html", context)


def product_search(request):
    query = request.GET.get("q", "").strip()
    results = Product.objects.none()
    if query:
        results = Product.objects.filter(is_active=True).filter(
            models_q(query)
        )
    return render(request, "catalog/search_results.html", {"query": query, "results": results})


def models_q(query):
    from django.db.models import Q
    return (
        Q(name__icontains=query)
        | Q(short_description__icontains=query)
        | Q(description__icontains=query)
        | Q(reference__icontains=query)
    )
