from django.core.management.base import BaseCommand

from partners.models import Partner, PartnerCategory


class Command(BaseCommand):
    help = "Crée des partenaires d'exemple à personnaliser depuis l'admin."

    def handle(self, *args, **options):
        sample_partners = [
            dict(name="Distributeur Alger Centre", category=PartnerCategory.DISTRIBUTOR, city="Alger", order=1),
            dict(name="Distributeur Oran", category=PartnerCategory.DISTRIBUTOR, city="Oran", order=2),
            dict(name="Installateur CVC Est", category=PartnerCategory.INSTALLER, city="Constantine", order=3),
            dict(name="Client grand compte — Industrie", category=PartnerCategory.CLIENT, city="Bab Ezzouar", order=4),
        ]
        for data in sample_partners:
            Partner.objects.update_or_create(name=data["name"], defaults=data)

        self.stdout.write(self.style.SUCCESS(
            f"{Partner.objects.count()} partenaires d'exemple créés. "
            "Modifiez-les (logo, site web...) depuis l'administration."
        ))
