from django.contrib import admin
from .models import ContactMessage, SiteSettings, CMSPage, CMSMedia


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "created_at", "is_read")
    list_editable = ("is_read",)
    list_filter = ("is_read", "created_at")
    search_fields = ("name", "email", "message")
    readonly_fields = ("name", "email", "phone", "company", "subject", "message", "created_at")


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("company_name", "phone", "email")

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()


@admin.register(CMSPage)
class CMSPageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "layout_mode", "is_published", "show_in_nav", "is_homepage", "updated_at")
    list_filter = ("is_published", "layout_mode", "show_in_nav", "show_in_footer")
    search_fields = ("title", "slug", "meta_description")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(CMSMedia)
class CMSMediaAdmin(admin.ModelAdmin):
    list_display = ("title", "file", "uploaded_at")
    search_fields = ("title",)
