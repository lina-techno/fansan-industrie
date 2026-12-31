from django.db import models
from django.contrib.auth.models import User


class ContactMessage(models.Model):
    """Message envoyé depuis le formulaire de contact du site public."""

    name = models.CharField("Nom", max_length=120)
    email = models.EmailField("E-mail")
    phone = models.CharField("Téléphone", max_length=30, blank=True)
    company = models.CharField("Société", max_length=140, blank=True)
    subject = models.CharField("Sujet", max_length=160, blank=True)
    message = models.TextField("Message")
    created_at = models.DateTimeField("Reçu le", auto_now_add=True)
    is_read = models.BooleanField("Lu", default=False)

    class Meta:
        verbose_name = "Message de contact"
        verbose_name_plural = "Messages de contact"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.subject or 'Sans sujet'}"


class SiteSettings(models.Model):
    """Réglages généraux du site (singleton géré depuis l'admin)."""

    # Identité & Entreprise
    company_name = models.CharField("Nom de l'entreprise", max_length=140, default="SARL FAN SAN Industrie")
    short_name = models.CharField("Nom court / Marque", max_length=60, default="FAN SAN INDUSTRIE")
    tagline = models.CharField("Slogan", max_length=200, default="Ventilation Industrielle & Matériel Électrique Makel")
    intro_text = models.TextField(
        "Texte de présentation",
        blank=True,
        default="SARL FAN SAN Industrie conçoit, fabrique et distribue des extracteurs d'air industriels, des turbines centrifuges, des tourelles de désenfumage F400 120 et du matériel électrique modulaire sous licence exclusive Makel en Algérie.",
    )
    legal_info = models.CharField("Mentions légales / Registre", max_length=200, default="Registre du Commerce & Agrément Industriel")
    copyright_text = models.CharField("Texte de copyright", max_length=200, default="SARL FAN SAN Industrie — Tous droits réservés.")

    # Coordonnées & Horaires (vides par défaut - masquées sur le site public jusqu'à saisie par l'administrateur)
    phone = models.CharField("Téléphone principal", max_length=50, blank=True, default="")
    phone_secondary = models.CharField("Téléphone secondaire", max_length=50, blank=True, default="")
    email = models.EmailField("E-mail commercial", blank=True, default="")
    address = models.CharField("Adresse complète", max_length=240, blank=True, default="")
    city = models.CharField("Ville & Wilaya", max_length=80, blank=True, default="")
    working_hours = models.CharField("Horaires de travail", max_length=100, blank=True, default="")
    working_days_note = models.CharField("Note horaires / réactivité", max_length=150, blank=True, default="")

    # Barre Supérieure & En-tête
    topbar_badge = models.CharField("Badge barre supérieure", max_length=120, default="FABRICANT INDUSTRIEL ALGÉRIEN CERTIFIÉ")

    # Section Hero (Accueil)
    hero_badge = models.CharField("Badge Hero", max_length=140, default="FABRICANT INDUSTRIEL EN ALGÉRIE • GAMME OFFICIELLE MAKEL")
    hero_title = models.CharField("Titre principal Hero", max_length=200, default="De l'air qui circule à l'électricité qui tient.")
    hero_title_accent = models.CharField("Mot mis en valeur (orange)", max_length=60, default="électricité")
    hero_description = models.TextField(
        "Description Hero",
        blank=True,
        default="SARL FAN SAN Industrie conçoit, fabrique et distribue des extracteurs d'air industriels, des turbines centrifuges, des tourelles de désenfumage F400 120 et du matériel électrique modulaire sous licence exclusive Makel.",
    )
    hero_cta_primary = models.CharField("Bouton primaire Hero", max_length=60, default="Explorer le Catalogue")
    hero_cta_secondary = models.CharField("Bouton secondaire Hero", max_length=60, default="Demander un Chiffrage")
    hero_caption_title = models.CharField("Légende photo Hero - Titre", max_length=100, default="Extracteur Hélicoïde Mural Ø500mm")
    hero_caption_sub = models.CharField("Légende photo Hero - Détails", max_length=140, default="Série FS-EXT-500M • Débit 7 800 m³/h • IP55")
    hero_caption_badge = models.CharField("Badge photo Hero", max_length=50, default="EN PRODUCTION")

    # Bandeau Statistiques
    stat_1_val = models.CharField("Stat 1 - Valeur", max_length=40, default="+15 Ans")
    stat_1_label = models.CharField("Stat 1 - Libellé", max_length=160, default="D'expérience industrielle et d'ingénierie aéraulique en Algérie")
    stat_2_val = models.CharField("Stat 2 - Valeur", max_length=40, default="+150 Réf.")
    stat_2_label = models.CharField("Stat 2 - Libellé", max_length=160, default="Équipements de ventilation, gaines et appareillages Makel")
    stat_3_val = models.CharField("Stat 3 - Valeur", max_length=40, default="F400 120")
    stat_3_label = models.CharField("Stat 3 - Libellé", max_length=160, default="Tourelles de désenfumage certifiées 400°C / 2h conformes ERP")
    stat_4_val = models.CharField("Stat 4 - Valeur", max_length=40, default="48 Heures")
    stat_4_label = models.CharField("Stat 4 - Libellé", max_length=160, default="Délais d'étude technique, dimensionnement et chiffrage express")

    # Pôles d'expertise (Titres)
    domains_tag = models.CharField("Tag Pôles", max_length=80, default="NOS PÔLES D'EXPERTISE")
    domains_title = models.CharField("Titre Pôles", max_length=180, default="Deux métiers industriels, une même exigence de robustesse")
    domains_subtitle = models.TextField(
        "Sous-titre Pôles",
        blank=True,
        default="De la gestion des flux d'air les plus exigeants à la distribution électrique de puissance, découvrez nos solutions techniques conçues pour durer.",
    )

    # Applications industrielles (4 onglets dynamiques)
    app_1_tab = models.CharField("App 1 - Onglet", max_length=60, default="Atelier & Hangar Industriel")
    app_1_title = models.CharField("App 1 - Titre", max_length=140, default="Ventilation et Dépoussiérage d'Ateliers & Hangars")
    app_1_desc = models.TextField(
        "App 1 - Description",
        default="Pour les locaux à forte charge calorifique, poussières ou vapeurs d'usinage, nous recommandons nos extracteurs hélicoïdes muraux série FS-EXT (débits de 4 500 à 25 000 m³/h) associés à des turbines centrifuges de captage à la source.",
    )

    app_2_tab = models.CharField("App 2 - Onglet", max_length=60, default="Cuisine Professionnelle / CHR")
    app_2_title = models.CharField("App 2 - Titre", max_length=140, default="Hottes et Extraction de Cuisines Commerciales & Restaurants")
    app_2_desc = models.TextField(
        "App 2 - Description",
        default="Évacuation des graisses et des buées chaudes par caissons double peau insonorisés 400°C / 2h, avec bac de récupération des graisses et moteur hors du flux d'air chaud.",
    )

    app_3_tab = models.CharField("App 3 - Onglet", max_length=60, default="Bâtiment Tertiaire & ERP")
    app_3_title = models.CharField("App 3 - Titre", max_length=140, default="Désenfumage de Sécurité pour ERP & Bâtiments Collectifs")
    app_3_desc = models.TextField(
        "App 3 - Description",
        default="Tourelles de toiture centrifuges certifiées F400 120 (NF EN 12101-3), équipées d'interrupteurs cadenassables de proximité et de volets de surpression automatiques.",
    )

    app_4_tab = models.CharField("App 4 - Onglet", max_length=60, default="Tableaux & Répartition Électrique")
    app_4_title = models.CharField("App 4 - Titre", max_length=140, default="Distribution, Coffrets & Appareillages Makel")
    app_4_desc = models.TextField(
        "App 4 - Description",
        default="Armoires électriques équipées en disjoncteurs magnéto-thermiques C60, différentiels 30mA et coffrets étanches IP65 pour la protection de vos machines et départs d'ateliers.",
    )

    # Engagements & Qualité
    commitments_tag = models.CharField("Tag Engagements", max_length=80, default="ENGAGEMENT QUALITÉ")
    commitments_title = models.CharField("Titre Engagements", max_length=180, default="Pourquoi les professionnels choisissent FAN SAN Industrie")
    commitments_subtitle = models.TextField(
        "Sous-titre Engagements",
        default="Chaque équipement qui sort de nos ateliers est soumis à des tests stricts d'équilibrage dynamique, d'isolement diélectrique et de conformité aéraulique.",
    )

    # Bandeau Appel à l'Action (CTA Devis)
    cta_title = models.CharField("Titre Appel Devis", max_length=160, default="Un projet de ventilation ou d'installation électrique ?")
    cta_subtitle = models.TextField(
        "Texte Appel Devis",
        default="Décrivez vos besoins à nos ingénieurs technico-commerciaux. Réponse et chiffrage détaillés sous 48 heures.",
    )
    cta_btn_text = models.CharField("Bouton Demande Devis", max_length=60, default="Demander un Devis Rapide")

    # Page À Propos
    about_tag = models.CharField("Tag Page À Propos", max_length=80, default="SAVOIR-FAIRE INDUSTRIEL ALGÉRIEN")
    about_title = models.CharField("Titre Page À Propos", max_length=180, default="Une ingénierie de pointe au service de l'air et de l'énergie")
    about_lead = models.TextField(
        "Chapeau Page À Propos",
        default="SARL FAN SAN Industrie s'est imposée comme un acteur de référence dans la conception aéraulique, l'assemblage de ventilateurs industriels et la distribution d'appareillages électriques de protection sous licence officielle Makel en Algérie.",
    )
    about_team_title = models.CharField("Titre Section Équipe", max_length=180, default="Une équipe d'experts dédiée à la fiabilité de vos installations")
    about_team_text = models.TextField(
        "Texte Section Équipe",
        default="Nos ingénieurs et techniciens cumulent des décennies d'expérience pratique dans la mécanique des fluides, la ventilation de confort, le désenfumage d'urgence et l'électrotechnique industrielle. Que ce soit pour équiper un nouvel atelier agroalimentaire, désenfumer un centre commercial ou sécuriser les départs de puissance d'un site pétrochimique, FAN SAN Industrie vous apporte des solutions éprouvées, pérennes et conformes aux réglementations les plus strictes.",
    )

    # Pied de page & Certifications
    footer_certifications = models.CharField(
        "Certifications Footer (séparées par virgules)",
        max_length=200,
        default="NORME CE, IANOR CONFORME, F400 120 HOMOLOGUÉ",
    )

    # Réseaux Sociaux
    facebook_url = models.URLField("Facebook", blank=True)
    linkedin_url = models.URLField("LinkedIn", blank=True)
    youtube_url = models.URLField("YouTube", blank=True)

    class Meta:
        verbose_name = "Réglages du site"
        verbose_name_plural = "Réglages du site"

    def __str__(self):
        return "Réglages du site FAN SAN"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        from django.core.cache import cache
        cached = cache.get("fansan_site_settings")
        if cached is not None:
            return cached
        obj, _ = cls.objects.get_or_create(pk=1)
        cache.set("fansan_site_settings", obj, 300)
        return obj

    @property
    def formatted_hero_title(self):
        title = self.hero_title or "De l'air qui circule à l'électricité qui tient."
        accent = self.hero_title_accent or "électricité"
        if accent and accent in title:
            parts = title.split(accent, 1)
            return f'{parts[0]}<span class="accent">{accent}</span>{parts[1]}'
        return title

    @property
    def footer_certifications_list(self):
        if not self.footer_certifications:
            return ["NORME CE", "IANOR CONFORME", "F400 120 HOMOLOGUÉ"]
        return [c.strip() for c in self.footer_certifications.split(",") if c.strip()]


class CMSPage(models.Model):
    """Page dynamique gérée via le constructeur visuel GrapesJS (CMS complet)."""

    LAYOUT_CHOICES = [
        ("site_layout", "Intégré au site (avec En-tête & Pied de page FAN SAN)"),
        ("standalone", "Page autonome / Landing Page plein écran"),
    ]

    title = models.CharField("Titre de la page", max_length=180)
    slug = models.SlugField("URL (slug)", max_length=180, unique=True)
    meta_description = models.TextField("Méta-description SEO", blank=True)
    layout_mode = models.CharField(
        "Mode d'affichage", max_length=20, choices=LAYOUT_CHOICES, default="site_layout"
    )
    html_content = models.TextField("Contenu HTML généré", blank=True)
    css_content = models.TextField("Feuille de style CSS générée", blank=True)
    gjs_data = models.TextField("Données projet GrapesJS (JSON)", blank=True)

    is_published = models.BooleanField("Publiée en ligne", default=True)
    show_in_nav = models.BooleanField("Afficher dans le menu principal", default=False)
    show_in_footer = models.BooleanField("Afficher dans le pied de page", default=False)
    is_homepage = models.BooleanField("Utiliser comme Page d'Accueil principale", default=False)
    nav_order = models.PositiveIntegerField("Ordre d'affichage", default=10)

    created_at = models.DateTimeField("Créée le", auto_now_add=True)
    updated_at = models.DateTimeField("Modifiée le", auto_now=True)

    class Meta:
        verbose_name = "Page CMS"
        verbose_name_plural = "Pages CMS"
        ordering = ["nav_order", "-updated_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.is_homepage:
            CMSPage.objects.exclude(pk=self.pk).filter(is_homepage=True).update(is_homepage=False)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        if self.is_homepage:
            return "/"
        return f"/p/{self.slug}/"


class CMSMedia(models.Model):
    """Bibliothèque média pour le gestionnaire d'images GrapesJS."""

    title = models.CharField("Nom du fichier", max_length=160, blank=True)
    file = models.ImageField("Image", upload_to="cms_media/")
    uploaded_at = models.DateTimeField("Téléversé le", auto_now_add=True)

    class Meta:
        verbose_name = "Média CMS"
        verbose_name_plural = "Médias CMS"
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title or self.file.name


class PanelUserAccess(models.Model):
    """Permissions granulaires par page pour les comptes administrateurs / collaborateurs."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="panel_access"
    )

    can_dashboard = models.BooleanField("Tableau de bord", default=True)
    can_products = models.BooleanField("Catalogue Produits", default=True)
    can_vitrine = models.BooleanField("Sélection Vitrine", default=True)
    can_categories = models.BooleanField("Catégories & Familles", default=True)
    can_brands = models.BooleanField("Marques (Makel...)", default=True)
    can_cms_media = models.BooleanField("Médiathèque CMS", default=True)
    can_partners = models.BooleanField("Partenaires & Réseau", default=True)
    can_messages = models.BooleanField("Messages & Devis", default=True)
    can_team = models.BooleanField("Comptes & Accès", default=False)
    can_settings = models.BooleanField("Paramètres du site", default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Autorisations Panel Utilisateur"
        verbose_name_plural = "Autorisations Panel Utilisateurs"

    def __str__(self):
        return f"Accès Panel de {self.user.username}"

    def has_perm(self, page_code):
        if self.user.is_superuser:
            return True
        attr = f"can_{page_code}"
        return getattr(self, attr, False)

    def allowed_pages(self):
        """Retourne la liste des codes de pages autorisées."""
        if self.user.is_superuser:
            return [
                "dashboard", "products", "vitrine", "categories",
                "brands", "cms_media", "partners", "messages",
                "team", "settings"
            ]
        perms = [
            ("dashboard", self.can_dashboard),
            ("products", self.can_products),
            ("vitrine", self.can_vitrine),
            ("categories", self.can_categories),
            ("brands", self.can_brands),
            ("cms_media", self.can_cms_media),
            ("partners", self.can_partners),
            ("messages", self.can_messages),
            ("team", self.can_team),
            ("settings", self.can_settings),
        ]
        return [code for code, allowed in perms if allowed]


def get_user_panel_access(user):
    """Récupère ou initialise automatiquement les autorisations panel d'un utilisateur."""
    if not user or not user.is_authenticated:
        return None
    try:
        return user.panel_access
    except (PanelUserAccess.DoesNotExist, AttributeError):
        is_sup = bool(getattr(user, "is_superuser", False))
        access, _ = PanelUserAccess.objects.get_or_create(
            user=user,
            defaults={
                "can_dashboard": True,
                "can_products": True,
                "can_vitrine": True,
                "can_categories": True,
                "can_brands": True,
                "can_cms_media": True,
                "can_partners": True,
                "can_messages": True,
                "can_team": is_sup,
                "can_settings": is_sup,
            },
        )
        return access


from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache

@receiver([post_save, post_delete], sender=SiteSettings)
@receiver([post_save, post_delete], sender=CMSPage)
def clear_core_cache(sender, **kwargs):
    cache.clear()

