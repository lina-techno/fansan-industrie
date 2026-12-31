from django.db import models
from django.utils.text import slugify


class PartnerCategory(models.TextChoices):
    DISTRIBUTOR = "distributeur", "Distributeur"
    INSTALLER = "installateur", "Installateur / intégrateur"
    SUPPLIER = "fournisseur", "Fournisseur"
    CLIENT = "client", "Client grand compte"


class Partner(models.Model):
    """Un partenaire, distributeur ou client mis en avant sur le site."""

    name = models.CharField("Nom", max_length=140)
    slug = models.SlugField("Slug", max_length=160, unique=True, blank=True)
    category = models.CharField(
        "Type de partenaire", max_length=20,
        choices=PartnerCategory.choices, default=PartnerCategory.DISTRIBUTOR
    )
    logo = models.ImageField("Logo", upload_to="partners/", blank=True, null=True)
    website = models.URLField("Site web", blank=True)
    city = models.CharField("Ville", max_length=100, blank=True)
    country = models.CharField("Pays", max_length=100, default="Algérie")
    description = models.CharField("Description courte", max_length=240, blank=True)
    order = models.PositiveIntegerField("Ordre d'affichage", default=0)
    is_active = models.BooleanField("Visible sur le site", default=True)

    class Meta:
        verbose_name = "Partenaire"
        verbose_name_plural = "Partenaires"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
