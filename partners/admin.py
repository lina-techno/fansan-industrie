from django.contrib import admin
from .models import Partner


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "city", "country", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("category", "country", "is_active")
    search_fields = ("name", "city")
    prepopulated_fields = {"slug": ("name",)}
