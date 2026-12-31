from django.core.management.base import BaseCommand

from core.models import SiteSettings


class Command(BaseCommand):
    help = "Initialise les réglages généraux du site (à modifier ensuite depuis l'admin)."

    def handle(self, *args, **options):
        settings_obj = SiteSettings.load()
        settings_obj.tagline = "Ventilation, traitement de l'air & matériel électrique"
        settings_obj.intro_text = (
            "SARL FAN SAN Industrie conçoit et fabrique des solutions de ventilation, de "
            "traitement de l'air et du matériel électrique sous la marque Makel."
        )
        settings_obj.phone = "+213 (0)XX XX XX XX"
        settings_obj.email = "contact@fansan-industrie.dz"
        settings_obj.address = "Zone industrielle, Alger, Algérie"
        settings_obj.save()
        self.stdout.write(self.style.SUCCESS("Réglages du site initialisés. Modifiez-les depuis l'admin (coordonnées réelles)."))
