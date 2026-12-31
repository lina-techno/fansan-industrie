from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    """Une famille de produits (ex : Ventilation, Matériel électrique)."""

    name = models.CharField("Nom", max_length=120)
    slug = models.SlugField("Slug", max_length=140, unique=True, blank=True)
    short_description = models.CharField(
        "Description courte", max_length=240, blank=True,
        help_text="Affichée sous le titre de la catégorie sur le site."
    )
    description = models.TextField("Description détaillée", blank=True)
    image = models.ImageField("Image de couverture", upload_to="categories/", blank=True, null=True)
    order = models.PositiveIntegerField("Ordre d'affichage", default=0)
    is_active = models.BooleanField("Active", default=True)

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:category_detail", kwargs={"slug": self.slug})

    @property
    def active_products_count(self):
        return self.products.filter(is_active=True).count()


class Brand(models.Model):
    """Marque associée aux produits (ex : Makel)."""

    name = models.CharField("Nom", max_length=80)
    slug = models.SlugField("Slug", max_length=100, unique=True, blank=True)
    logo = models.ImageField("Logo", upload_to="brands/", blank=True, null=True)
    description = models.TextField("Description", blank=True)

    class Meta:
        verbose_name = "Marque"
        verbose_name_plural = "Marques"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    """Un produit ou une gamme de produits du catalogue."""

    category = models.ForeignKey(
        Category, verbose_name="Catégorie", on_delete=models.PROTECT, related_name="products"
    )
    brand = models.ForeignKey(
        Brand, verbose_name="Marque", on_delete=models.SET_NULL,
        related_name="products", blank=True, null=True
    )
    name = models.CharField("Nom", max_length=160)
    slug = models.SlugField("Slug", max_length=180, unique=True, blank=True)
    reference = models.CharField("Référence", max_length=60, blank=True)
    short_description = models.CharField("Description courte", max_length=240, blank=True)
    description = models.TextField("Description détaillée", blank=True)
    specifications = models.TextField(
        "Caractéristiques techniques", blank=True,
        help_text="Une caractéristique par ligne, format 'Clé : valeur'."
    )
    cover_image = models.ImageField("Image principale", upload_to="products/", blank=True, null=True)
    is_featured = models.BooleanField("Mise en avant (page d'accueil)", default=False)
    is_active = models.BooleanField("Actif / visible", default=True)
    created_at = models.DateTimeField("Créé le", auto_now_add=True)
    updated_at = models.DateTimeField("Mis à jour le", auto_now=True)

    class Meta:
        verbose_name = "Produit"
        verbose_name_plural = "Produits"
        ordering = ["-is_featured", "category__order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:product_detail", kwargs={"slug": self.slug})

    @property
    def spec_list(self):
        """Transforme le champ specifications en liste de tuples (clé, valeur)."""
        rows = []
        for line in (self.specifications or "").splitlines():
            line = line.strip()
            if not line:
                continue
            if ":" in line:
                key, value = line.split(":", 1)
                rows.append((key.strip(), value.strip()))
            else:
                rows.append((line, ""))
        return rows


class ProductImage(models.Model):
    """Image additionnelle pour la galerie d'un produit."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="gallery_images")
    image = models.ImageField("Image", upload_to="products/gallery/")
    caption = models.CharField("Légende", max_length=160, blank=True)
    order = models.PositiveIntegerField("Ordre", default=0)

    class Meta:
        verbose_name = "Image produit"
        verbose_name_plural = "Images produit"
        ordering = ["order"]

    def __str__(self):
        return f"{self.product.name} - image {self.order}"


from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache

@receiver([post_save, post_delete], sender=Category)
@receiver([post_save, post_delete], sender=Brand)
@receiver([post_save, post_delete], sender=Product)
def clear_catalog_cache(sender, **kwargs):
    cache.clear()

