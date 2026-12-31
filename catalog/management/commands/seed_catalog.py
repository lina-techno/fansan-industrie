from django.core.files import File
from django.core.management.base import BaseCommand

from catalog.models import Category, Brand, Product


class Command(BaseCommand):
    help = "Crée les catégories, marques et produits de départ pour FAN SAN Industrie."

    def handle(self, *args, **options):
        ventilation, _ = Category.objects.update_or_create(
            slug="ventilation-traitement-de-lair",
            defaults=dict(
                name="Ventilation & traitement de l'air",
                short_description="Extraction, renouvellement et circulation de l'air pour le résidentiel, le commercial et l'industriel.",
                description=(
                    "SARL FAN SAN Industrie conçoit et fabrique une gamme complète d'équipements "
                    "destinés à l'extraction, au renouvellement et à la circulation de l'air. "
                    "Ces équipements sont conçus pour garantir une performance optimale, une faible "
                    "consommation énergétique et une grande durabilité."
                ),
                order=1,
            ),
        )

        electrique, _ = Category.objects.update_or_create(
            slug="materiel-electrique",
            defaults=dict(
                name="Matériel électrique",
                short_description="Fabrication et assemblage d'appareillages électriques sous la marque Makel.",
                description=(
                    "SARL FAN SAN Industrie assure la fabrication et l'assemblage de matériel "
                    "électrique sous la marque Makel, selon des normes de qualité rigoureuses "
                    "afin de garantir la sécurité des installations électriques."
                ),
                order=2,
            ),
        )

        makel, _ = Brand.objects.update_or_create(
            slug="makel",
            defaults=dict(name="Makel", description="Marque de matériel électrique fabriquée par FAN SAN Industrie."),
        )

        products = [
            dict(
                category=ventilation,
                name="Extracteur d'air résidentiel",
                short_description="Extraction d'air pour cuisines, salles de bains et pièces humides.",
                description="Extracteur d'air conçu pour une faible consommation énergétique et un fonctionnement silencieux en usage résidentiel.",
                specifications="Débit d'air : à préciser\nNiveau sonore : à préciser\nAlimentation : 220V",
                is_featured=True,
            ),
            dict(
                category=ventilation,
                name="Extracteur d'air industriel",
                short_description="Solution d'extraction pour ateliers, entrepôts et locaux techniques.",
                description="Conçu pour les environnements industriels exigeants, avec une grande durabilité et une performance optimale.",
                specifications="Débit d'air : à préciser\nMatériau : à préciser\nAlimentation : triphasé",
                is_featured=True,
            ),
            dict(
                category=ventilation,
                name="Turbine de ventilation",
                short_description="Turbine statique pour le renouvellement d'air en toiture.",
                description="Turbine de ventilation destinée à la circulation naturelle de l'air, adaptée aux applications commerciales et industrielles.",
                specifications="Diamètre : à préciser\nMatériau : acier galvanisé\nInstallation : toiture",
                is_featured=True,
            ),
            dict(
                category=electrique,
                brand=makel,
                name="Disjoncteur Makel",
                short_description="Disjoncteur pour la protection des installations électriques.",
                description="Fabriqué selon des normes de qualité rigoureuses pour garantir la sécurité des installations électriques.",
                specifications="Calibre : à préciser\nPouvoir de coupure : à préciser\nNorme : à préciser",
                is_featured=True,
            ),
            dict(
                category=electrique,
                brand=makel,
                name="Tableau de distribution électrique Makel",
                short_description="Tableau de distribution pour installations résidentielles et tertiaires.",
                description="Assemblage réalisé en interne, conforme aux exigences de sécurité des installations électriques.",
                specifications="Nombre de modules : à préciser\nIndice de protection : à préciser",
                is_featured=True,
            ),
            dict(
                category=electrique,
                brand=makel,
                name="Appareillage électrique Makel",
                short_description="Interrupteurs, prises et accessoires de commande.",
                description="Gamme d'appareillages électriques pensée pour la fiabilité et la simplicité d'installation.",
                specifications="Finition : à préciser\nCompatibilité : cadre européen standard",
                is_featured=False,
            ),
        ]

        for data in products:
            Product.objects.update_or_create(
                name=data["name"],
                defaults=data,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Catalogue initialisé : {Category.objects.count()} catégories, "
            f"{Product.objects.count()} produits."
        ))
