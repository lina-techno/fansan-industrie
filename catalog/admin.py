from django.contrib import admin
from .models import Category, Brand, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "active_products_count", "order", "is_active")
    list_editable = ("order", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "brand", "reference", "is_featured", "is_active", "updated_at")
    list_editable = ("is_featured", "is_active")
    list_filter = ("category", "brand", "is_active", "is_featured")
    search_fields = ("name", "reference", "short_description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline]
    fieldsets = (
        ("Informations générales", {
            "fields": ("category", "brand", "name", "slug", "reference", "cover_image")
        }),
        ("Contenu", {
            "fields": ("short_description", "description", "specifications")
        }),
        ("Visibilité", {
            "fields": ("is_active", "is_featured")
        }),
    )
