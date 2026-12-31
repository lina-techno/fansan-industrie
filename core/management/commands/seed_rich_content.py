import os
import io
from PIL import Image, ImageDraw, ImageFont
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from catalog.models import Category, Brand, Product, ProductImage
from core.models import SiteSettings, ContactMessage, CMSPage
from fansan.panel_views import _get_cms_starter_content
from partners.models import Partner, PartnerCategory


def generate_product_image(title, subtitle, ref, category_name, color_accent="#F47421"):
    """Génère un visuel technique industriel haute définition 800x600 px."""
    width, height = 800, 600
    img = Image.new("RGB", (width, height), color="#1A1D21")
    draw = ImageDraw.Draw(img)

    # 1. Grille technique d'arrière-plan (effet blueprint / DAO industriel)
    grid_color = "#24282F"
    grid_sub = "#1E2228"
    for x in range(0, width, 20):
        c = grid_color if x % 100 == 0 else grid_sub
        draw.line([(x, 0), (x, height)], fill=c, width=1)
    for y in range(0, height, 20):
        c = grid_color if y % 100 == 0 else grid_sub
        draw.line([(0, y), (width, y)], fill=c, width=1)

    # 2. Cadre technique industriel
    draw.rectangle([(24, 24), (width - 24, height - 24)], outline="#323740", width=2)
    draw.rectangle([(28, 28), (width - 28, height - 28)], outline="#24282E", width=1)

    # Repères aux angles (visée technique)
    corners = [(36, 36), (width - 36, 36), (36, height - 36), (width - 36, height - 36)]
    for cx, cy in corners:
        draw.line([(cx - 8, cy), (cx + 8, cy)], fill=color_accent, width=2)
        draw.line([(cx, cy - 8), (cx, cy + 8)], fill=color_accent, width=2)

    # 3. Silhouette géométrique technique centrale (dessin vectoriel)
    mid_x, mid_y = width // 2, 270
    
    # Cercle turbine ou boîtier
    if "Turbine" in title or "Extracteur" in title or "Tourelle" in title or "Aérateur" in title or "Caisson" in title:
        # Turbine / Ventilateur industriel
        draw.ellipse([(mid_x - 130, mid_y - 130), (mid_x + 130, mid_y + 130)], outline="#3A404D", width=6)
        draw.ellipse([(mid_x - 110, mid_y - 110), (mid_x + 110, mid_y + 110)], outline=color_accent, width=3)
        draw.ellipse([(mid_x - 45, mid_y - 45), (mid_x + 45, mid_y + 45)], fill="#23272F", outline=color_accent, width=3)
        # Pales du rotor
        import math
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            x1 = mid_x + math.cos(rad) * 45
            y1 = mid_y + math.sin(rad) * 45
            x2 = mid_x + math.cos(rad + 0.35) * 105
            y2 = mid_y + math.sin(rad + 0.35) * 105
            draw.line([(x1, y1), (x2, y2)], fill="#E5E7EB", width=4)
        # Flèches de flux d'air
        draw.arc([(mid_x - 145, mid_y - 145), (mid_x + 145, mid_y + 145)], start=30, end=150, fill=color_accent, width=3)
    else:
        # Matériel électrique Makel (Disjoncteur / Tableau / Appareillage)
        # Boîtier modulaire
        draw.rectangle([(mid_x - 100, mid_y - 120), (mid_x + 100, mid_y + 120)], fill="#23272F", outline="#3A404D", width=4)
        draw.rectangle([(mid_x - 90, mid_y - 110), (mid_x + 90, mid_y - 70)], fill="#1E2228", outline="#323740", width=2)
        # Manette ou écran
        draw.rectangle([(mid_x - 20, mid_y - 30), (mid_x + 20, mid_y + 40)], fill=color_accent, outline="#FFFFFF", width=2)
        draw.line([(mid_x - 80, mid_y + 80), (mid_x + 80, mid_y + 80)], fill="#4B5563", width=2)
        # Symbole électrique terre ou éclair
        draw.line([(mid_x, mid_y + 65), (mid_x, mid_y + 95)], fill="#10B981", width=3)
        draw.line([(mid_x - 15, mid_y + 75), (mid_x + 15, mid_y + 75)], fill="#10B981", width=3)
        draw.line([(mid_x - 8, mid_y + 85), (mid_x + 8, mid_y + 85)], fill="#10B981", width=2)

    # 4. Bandeau supérieur : FAN SAN Industrie & Catégorie
    draw.rectangle([(40, 40), (width - 40, 85)], fill="#121417", outline="#2D323A", width=1)
    draw.rectangle([(40, 40), (48, 85)], fill=color_accent)
    
    # Textes
    # Catégorie & Badge
    draw.text((60, 48), category_name.upper(), fill=color_accent)
    draw.text((60, 66), "SARL FAN SAN INDUSTRIE • CONCEPTION & FABRICATION", fill="#9CA3AF")
    draw.text((width - 180, 56), f"RÉF: {ref}", fill="#FFFFFF")

    # 5. Bandeau inférieur : Titre du produit et spécifications clés
    draw.rectangle([(40, height - 125), (width - 40, height - 45)], fill="#121417", outline="#2D323A", width=1)
    draw.rectangle([(40, height - 125), (width - 40, height - 122)], fill=color_accent)
    
    draw.text((58, height - 115), title, fill="#FFFFFF")
    draw.text((58, height - 90), subtitle, fill="#9CA3AF")
    draw.text((width - 220, height - 85), "NORMES CE / IANOR", fill="#10B981")

    # 6. Sauvegarde en mémoire
    buffer = io.BytesIO()
    img.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Initialise des données industrielles riches, complètes et professionnelles pour FAN SAN Industrie."

    def handle(self, *args, **options):
        self.stdout.write("--> Mise à jour des paramètres du site...")
        settings_obj = SiteSettings.load()
        settings_obj.company_name = "SARL FAN SAN Industrie"
        settings_obj.short_name = "FAN SAN INDUSTRIE"
        settings_obj.tagline = "Ventilation Industrielle & Matériel Électrique Makel"
        settings_obj.intro_text = (
            "SARL FAN SAN Industrie conçoit, fabrique et distribue en Algérie des solutions robustes "
            "de ventilation industrielle, d'extraction d'air, de désenfumage normé et d'appareillages "
            "électriques modulaires sous la marque officielle Makel."
        )
        settings_obj.legal_info = "Registre du Commerce & Agrément Industriel"
        settings_obj.copyright_text = "SARL FAN SAN Industrie — Tous droits réservés."
        settings_obj.phone = "+213 (0) 23 85 41 20"
        settings_obj.phone_secondary = "+213 (0) 23 85 41 21"
        settings_obj.email = "contact@fansan-industrie.com"
        settings_obj.address = ""
        settings_obj.city = ""
        settings_obj.phone = ""
        settings_obj.email = ""
        settings_obj.working_hours = "Dim – Jeu : 08h00 – 16h30"
        settings_obj.working_days_note = "Bureau d'études ouvert du Dimanche au Jeudi • Réponse sous 48h"
        settings_obj.topbar_badge = "FABRICANT INDUSTRIEL ALGÉRIEN CERTIFIÉ"
        settings_obj.hero_badge = "FABRICANT INDUSTRIEL EN ALGÉRIE • GAMME OFFICIELLE MAKEL"
        settings_obj.hero_title = "De l'air qui circule à l'électricité qui tient."
        settings_obj.hero_title_accent = "électricité"
        settings_obj.hero_description = (
            "SARL FAN SAN Industrie conçoit, fabrique et distribue des extracteurs d'air industriels, "
            "des turbines centrifuges, des tourelles de désenfumage F400 120 et du matériel électrique "
            "modulaire sous licence exclusive Makel."
        )
        settings_obj.hero_cta_primary = "Explorer le Catalogue"
        settings_obj.hero_cta_secondary = "Demander un Chiffrage"
        settings_obj.hero_caption_title = "Extracteur Hélicoïde Mural Ø500mm"
        settings_obj.hero_caption_sub = "Série FS-EXT-500M • Débit 7 800 m³/h • IP55"
        settings_obj.hero_caption_badge = "EN PRODUCTION"
        settings_obj.stat_1_val = "+15 Ans"
        settings_obj.stat_1_label = "D'expérience industrielle et d'ingénierie aéraulique en Algérie"
        settings_obj.stat_2_val = "+150 Réf."
        settings_obj.stat_2_label = "Équipements de ventilation, gaines et appareillages Makel"
        settings_obj.stat_3_val = "F400 120"
        settings_obj.stat_3_label = "Tourelles de désenfumage certifiées 400°C / 2h conformes ERP"
        settings_obj.stat_4_val = "48 Heures"
        settings_obj.stat_4_label = "Délais d'étude technique, dimensionnement et chiffrage express"
        settings_obj.footer_certifications = "NORME CE, IANOR CONFORME, F400 120 HOMOLOGUÉ"
        settings_obj.facebook_url = "https://facebook.com/fansanindustrie"
        settings_obj.linkedin_url = "https://linkedin.com/company/fansan-industrie"
        settings_obj.save()

        self.stdout.write("--> Création des marques industrielles...")
        brand_fansan, _ = Brand.objects.update_or_create(
            slug="fansan-industrie",
            defaults=dict(
                name="FAN SAN Industrie",
                description="Conception et fabrication algérienne de solutions d'extraction, turbines et traitement d'air industriel."
            )
        )
        brand_makel, _ = Brand.objects.update_or_create(
            slug="makel",
            defaults=dict(
                name="Makel",
                description="Marque internationale réputée pour l'appareillage électrique modulaire, les disjoncteurs et les tableaux de distribution."
            )
        )

        self.stdout.write("--> Création des catégories de catalogue...")
        cat_ventilation_ind, _ = Category.objects.update_or_create(
            slug="ventilation-industrielle-extraction",
            defaults=dict(
                name="Ventilation Industrielle & Extraction",
                short_description="Extracteurs hélicoïdes, caissons insonorisés, turbines centrifuges et tourelles de toiture.",
                description=(
                    "Une gamme complète d'équipements de ventilation lourde et de traitement de l'air conçue pour les "
                    "ateliers industriels, les entrepôts de stockage, les parkings souterrains et les cuisines professionnelles. "
                    "Nos extracteurs et turbines garantissent un renouvellement d'air massif avec un rendement énergétique optimal."
                ),
                order=1,
                is_active=True,
            )
        )

        cat_desenfumage, _ = Category.objects.update_or_create(
            slug="desenfumage-securite-incendie",
            defaults=dict(
                name="Désenfumage & Sécurité Incendie",
                short_description="Tourelles de toiture et caissons d'évacuation certifiés F400 120 (400°C / 2 heures).",
                description=(
                    "Systèmes d'évacuation des fumées et des gaz chauds en cas de sinistre, conformes aux exigences "
                    "réglementaires des Établissements Recevant du Public (ERP) et des bâtiments industriels. "
                    "Tenue au feu certifiée 400°C pendant 120 minutes."
                ),
                order=2,
                is_active=True,
            )
        )

        cat_aeration_res, _ = Category.objects.update_or_create(
            slug="aeration-residentielle-tertiaire",
            defaults=dict(
                name="Aération Résidentielle & Tertiaire",
                short_description="Extracteurs muraux silencieux, aérateurs de gaine et solutions VMC pour habitat et bureaux.",
                description=(
                    "Appareils d'extraction d'air silencieux et compacts, spécialement conçus pour le renouvellement "
                    "de l'air dans les salles d'eau, cuisines résidentielles, bureaux et locaux commerciaux."
                ),
                order=3,
                is_active=True,
            )
        )

        cat_electrique, _ = Category.objects.update_or_create(
            slug="materiel-electrique-makel",
            defaults=dict(
                name="Matériel Électrique — Gamme Makel",
                short_description="Disjoncteurs modulaires magnéto-thermiques, différentiels, tableaux étanches IP65 et appareillage.",
                description=(
                    "SARL FAN SAN Industrie assemble et distribue les appareillages de protection électrique et de commande "
                    "sous la marque Makel. Disjoncteurs de fort pouvoir de coupure, coffrets étanches et accessoires fiables "
                    "garantissant la protection totale des personnes et des installations électriques."
                ),
                order=4,
                is_active=True,
            )
        )

        # Produits détaillés et réalistes
        products_data = [
            # 1. Ventilation industrielle
            {
                "category": cat_ventilation_ind,
                "brand": brand_fansan,
                "name": "Extracteur d'Air Hélicoïde Mural Ø500mm",
                "slug": "extracteur-helicoide-mural-d500",
                "reference": "FS-EXT-500M",
                "short_description": "Extracteur mural puissant pour ateliers, garages, hangars et entrepôts industriels.",
                "description": (
                    "L'extracteur hélicoïde mural FAN SAN FS-EXT-500M est conçu pour l'évacuation rapide des poussières, "
                    "vapeurs et fumées en environnement industriel exigeant. Doté d'une hélice en acier galvanisé équilibrée "
                    "dynamiquement et d'un moteur asynchrone IP55 monté sur roulements étanches, il assure un fonctionnement "
                    "continu sans surchauffe. Livré avec grille de protection anti-intrusion en fil d'acier zingué."
                ),
                "specifications": (
                    "Diamètre de virole : Ø 500 mm\n"
                    "Débit d'air nominal : 7 800 m³/h\n"
                    "Pression statique : 190 Pa\n"
                    "Puissance moteur : 0.55 kW (0.75 CV)\n"
                    "Vitesse de rotation : 1 400 tr/min (4 pôles)\n"
                    "Alimentation électrique : 230V monophasé / 400V triphasé\n"
                    "Indice de protection : IP55 classe F\n"
                    "Niveau sonore : 62 dB(A) à 3 mètres\n"
                    "Matériau : Cadre tôle acier avec peinture époxy thermo-durcie\n"
                    "Température d'air admise : -20°C à +60°C"
                ),
                "is_featured": True,
                "color": "#F47421",
            },
            {
                "category": cat_ventilation_ind,
                "brand": brand_fansan,
                "name": "Turbine Centrifuge Basse & Moyenne Pression",
                "slug": "turbine-centrifuge-moyenne-pression",
                "reference": "FS-TRB-400C",
                "short_description": "Turbine centrifuge à aubes inclinées vers l'arrière pour réseau de gaines et dépoussiérage.",
                "description": (
                    "Conçue pour surmonter les pertes de charge élevées dans les réseaux de gaines de ventilation complexes, "
                    "la turbine centrifuge FS-TRB-400C offre un rendement aéraulique supérieur à 82%. Volute mécano-soudée "
                    "en tôle d'acier avec bride de raccordement normalisée. Idéale pour le dépoussiérage d'ateliers de menuiserie, "
                    "l'extraction de cabines de peinture et le transport pneumatique léger."
                ),
                "specifications": (
                    "Type de rotor : Turbine à réaction (aubes inclinées vers l'arrière)\n"
                    "Débit d'air max : 14 500 m³/h\n"
                    "Pression statique max : 1 450 Pa\n"
                    "Puissance moteur : 4.0 kW (5.5 CV)\n"
                    "Rendement aéraulique : 83.5%\n"
                    "Alimentation : 400V triphasé 50Hz\n"
                    "Diamètre d'aspiration : Ø 400 mm\n"
                    "Bride de refoulement : 400 x 315 mm\n"
                    "Protection moteur : IP55 tropicalisé\n"
                    "Poids à vide : 85 kg"
                ),
                "is_featured": True,
                "color": "#F47421",
            },
            {
                "category": cat_ventilation_ind,
                "brand": brand_fansan,
                "name": "Caisson d'Extraction Insonorisé Double Peau",
                "slug": "caisson-extraction-insonorise-double-peau",
                "reference": "FS-CSN-350S",
                "short_description": "Caisson de ventilation ultra-silencieux avec isolation phonique haute densité en laine de roche.",
                "description": (
                    "Le caisson insonorisé double peau FS-CSN-350S répond aux exigences acoustiques les plus strictes pour les "
                    "cuisines commerciales, écoles, cliniques et plateaux de bureaux. Sa structure autoportante en profilés d'aluminium "
                    "avec panneaux amovibles double peau (épaisseur 25 mm) garantit une isolation thermique et acoustique exceptionnelle. "
                    "Moteur directement accouplé régulable en vitesse."
                ),
                "specifications": (
                    "Débit d'air : 3 600 m³/h à 250 Pa\n"
                    "Isolation acoustique : Double paroi 25 mm laine minérale M0 (incombustible)\n"
                    "Atténuation sonore : -24 dB(A)\n"
                    "Puissance absorbée : 0.75 kW\n"
                    "Alimentation : 230V monophasé 50Hz régulable\n"
                    "Raccordement aéraulique : Ø 355 mm (entrée / sortie en ligne)\n"
                    "Bac à condensats : Acier inoxydable avec purge intégrée\n"
                    "Maintenance : Accès rapide par panneaux démontables quart de tour"
                ),
                "is_featured": True,
                "color": "#F47421",
            },

            # 2. Désenfumage
            {
                "category": cat_desenfumage,
                "brand": brand_fansan,
                "name": "Tourelle de Toiture de Désenfumage F400 120",
                "slug": "tourelle-toiture-desenfumage-f400-120",
                "reference": "FS-TRL-630-DF",
                "short_description": "Tourelle de toiture à rejet horizontal ou vertical certifiée 400°C / 2 heures.",
                "description": (
                    "Spécifiquement homologuée pour l'évacuation des fumées de sinistre dans les ERP (centres commerciaux, "
                    "hôpitaux, salles de spectacles) et les bâtiments d'habitation de 3ème et 4ème famille. "
                    "Embase en tôle d'acier galvanisé, dôme en aluminium résistant aux intempéries marines et agressives, "
                    "et interrupteur cadenassable de proximité monté d'usine."
                ),
                "specifications": (
                    "Homologation incendie : Certifiée F400 120 (400°C / 120 min)\n"
                    "Débit de désenfumage : 18 200 m³/h\n"
                    "Pression disponible : 420 Pa\n"
                    "Moteur : Moteur électrique B3/B5 classe H - service S2 à chaud\n"
                    "Puissance moteur : 5.5 kW triphasé 400V\n"
                    "Diamètre embase : 850 x 850 mm\n"
                    "Réseau de rejet : Rejet vertical avec volets anti-retour automatiques\n"
                    "Interrupteur de proximité : Cadenassable 6 pôles monté en standard\n"
                    "Conformité réglementaire : Norme NF EN 12101-3"
                ),
                "is_featured": True,
                "color": "#DC2626",
            },

            # 3. Aération résidentielle
            {
                "category": cat_aeration_res,
                "brand": brand_fansan,
                "name": "Aérateur Mural Ultra-Silencieux SilentAir Ø100",
                "slug": "aerateur-mural-silentair-d100",
                "reference": "FS-SA-100T",
                "short_description": "Extracteur d'air décoratif avec clapet anti-retour et temporisation électronique réglable.",
                "description": (
                    "Solution idéale pour l'aération permanente ou intermittente des salles de bains, WC et petites pièces. "
                    "Niveau sonore quasiment inaudible de 25 dB(A) grâce à un moteur monté sur plots antivibratoires en élastomère. "
                    "Design extra-plat moderne s'intégrant discrètement sur tout mur ou plafond."
                ),
                "specifications": (
                    "Diamètre de raccordement : Ø 100 mm\n"
                    "Débit d'extraction : 95 m³/h\n"
                    "Niveau sonore : 25 dB(A) à 3m\n"
                    "Consommation électrique : 8 Watts seulement\n"
                    "Temporisation : Minuterie électronique réglable de 2 à 30 minutes\n"
                    "Protection eau/poussière : IP45 pour installation en Zone 1 salle d'eau\n"
                    "Clapet anti-retour : Volet papillon mécanique étanche anti-courant d'air\n"
                    "Alimentation : 220-240V ~ 50Hz"
                ),
                "is_featured": True,
                "color": "#059669",
            },

            # 4. Matériel Électrique Makel
            {
                "category": cat_electrique,
                "brand": brand_makel,
                "name": "Disjoncteur Modulaire Magnéto-Thermique Makel C60",
                "slug": "disjoncteur-modulaire-makel-c60",
                "reference": "MKL-MCB-16C",
                "short_description": "Disjoncteur divisionnaire 1P+N et 3P+N courbe C, pouvoir de coupure 6 kA / 10 kA.",
                "description": (
                    "Disjoncteur modulaire haute performance de la marque Makel, conçu pour la protection contre les surcharges "
                    "et courts-circuits des lignes électriques industrielles et résidentielles. Borne de raccordement sécurisée "
                    "anti-échauffement et indicateur visuel de déclenchement d'état mécanique (rouge/vert)."
                ),
                "specifications": (
                    "Marque : Makel (Licence officielle)\n"
                    "Calibres disponibles : 10A, 16A, 20A, 25A, 32A, 40A, 63A\n"
                    "Courbe de déclenchement : Courbe C (charges mixtes et moteurs légers)\n"
                    "Pouvoir de coupure : 6 000 A (EN 60898-1) / 10 kA (EN 60947-2)\n"
                    "Nombre de pôles : 1P, 1P+N, 2P, 3P, 3P+N, 4P\n"
                    "Tension nominale : 230V / 400V AC\n"
                    "Endurance mécanique : 20 000 cycles\n"
                    "Section raccordement câble : Jusqu'à 25 mm² rigide / 16 mm² souple\n"
                    "Conformité normative : IEC/EN 60898-1, marquage CE"
                ),
                "is_featured": True,
                "color": "#2563EB",
            },
            {
                "category": cat_electrique,
                "brand": brand_makel,
                "name": "Interrupteur Différentiel Haute Sensibilité Makel 30mA",
                "slug": "interrupteur-differentiel-makel-30ma",
                "reference": "MKL-RCD-40-30",
                "short_description": "Protection différentielle 30mA Type AC et Type A contre les fuites de courant et contacts directs.",
                "description": (
                    "Élément fondamental de la sécurité des personnes, l'interrupteur différentiel Makel 30mA coupe instantanément "
                    "l'alimentation dès détection d'un courant de fuite à la terre supérieur à 30mA. Mécanisme de déclenchement "
                    "immunisé contre les déclenchements intempestifs causés par les surtensions atmosphériques."
                ),
                "specifications": (
                    "Sensibilité différentielle (IΔn) : 30 mA (haute sensibilité)\n"
                    "Courant nominal (In) : 25A, 40A, 63A\n"
                    "Types de fuite détectés : Type AC (courants alternatifs) et Type A (composante continue)\n"
                    "Temps de réponse : Déclenchement instantané < 40 ms\n"
                    "Bouton de test : Contrôle périodique ergonomique en façade\n"
                    "Nombre de modules : 2 modules (monophasé) ou 4 modules (triphasé)\n"
                    "Tension assignée : 230V / 400V ~ 50Hz"
                ),
                "is_featured": False,
                "color": "#2563EB",
            },
            {
                "category": cat_electrique,
                "brand": brand_makel,
                "name": "Tableau de Distribution Étanche IP65 Makel",
                "slug": "tableau-distribution-etanche-ip65-makel",
                "reference": "MKL-BOX-24M",
                "short_description": "Coffret modulaire étanche résistant aux chocs IK08 pour ateliers, chantiers et extérieurs.",
                "description": (
                    "Coffret de répartition modulaire étanche Makel IP65 conçu en polycarbonate thermoplastique sans halogène, "
                    "résistant aux rayons ultraviolets et aux environnements poussiéreux ou humides. Porte transparente fumée "
                    "avec charnières renforcées et serrure optionnelle. Livré complet avec rails DIN et borniers de terre et neutre."
                ),
                "specifications": (
                    "Indice d'étanchéité : IP65 (étanche aux poussières et jets d'eau puissants)\n"
                    "Résistance mécanique aux chocs : IK08\n"
                    "Capacité modulaire : 12, 24 ou 36 modules DIN (1 à 3 rangées)\n"
                    "Matériau : Polycarbonate thermoplastique résistant aux UV et aux agents chimiques\n"
                    "Tenue au fil incandescent : 650°C auto-extinguible\n"
                    "Accessoires inclus : Bornier cuivre Terre + Neutre en clips rapide\n"
                    "Passe-câbles : Prédécoupés métriques souples ISO M20/M25/M32\n"
                    "Température de fonctionnement : -25°C à +85°C"
                ),
                "is_featured": True,
                "color": "#2563EB",
            },
            {
                "category": cat_electrique,
                "brand": brand_makel,
                "name": "Appareillage Étanche Makel Nemliyer IP54",
                "slug": "appareillage-etanche-makel-nemliyer-ip54",
                "reference": "MKL-NEM-2P-T",
                "short_description": "Prises de courant avec volet de protection et interrupteurs étanches saillie pour locaux techniques.",
                "description": (
                    "La gamme Makel Nemliyer IP54 est spécialement développée pour résister à l'eau, à l'humidité et à la poussière "
                    "dans les garages, buanderies, cuisines industrielles, laveries et locaux techniques industriels. Boîtier ergonomique "
                    "à double joint élastomère et membrane de presse-étoupe étanche."
                ),
                "specifications": (
                    "Indice de protection : IP54 certifié\n"
                    "Calibre : 16A - 250V~\n"
                    "Configuration : Prise 2P+T avec clapet à ressort / Interrupteur simple et va-et-vient\n"
                    "Matériau du boîtier : ABS anti-chocs gris clair avec couvercle fumé translucide\n"
                    "Entrées de câbles : Deux opercules étanches souples pour câbles jusqu'à 3x2.5 mm²\n"
                    "Fixation : Montage saillie rapide par vis inox imperdables\n"
                    "Normes : NF C 61-314, CEI 60884-1"
                ),
                "is_featured": False,
                "color": "#2563EB",
            },
        ]

        self.stdout.write("--> Création et mise à jour des produits avec visuels techniques...")
        for pdata in products_data:
            cat = pdata["category"]
            brd = pdata["brand"]
            name = pdata["name"]
            slug = pdata["slug"]
            ref = pdata["reference"]
            short_desc = pdata["short_description"]
            desc = pdata["description"]
            specs = pdata["specifications"]
            feat = pdata["is_featured"]
            color = pdata.get("color", "#F47421")

            prod, created = Product.objects.update_or_create(
                slug=slug,
                defaults=dict(
                    category=cat,
                    brand=brd,
                    name=name,
                    reference=ref,
                    short_description=short_desc,
                    description=desc,
                    specifications=specs,
                    is_featured=feat,
                    is_active=True,
                )
            )

            # Placeholder vide conforme au cahier des charges (visuels ajoutés ultérieurement)
            self.stdout.write(f"   [+] Produit enregistré: {name} (Réf: {ref})")

        # Mise à jour des partenaires
        self.stdout.write("--> Mise à jour du réseau de partenaires...")
        partners_data = [
            {
                "name": "SARL ClimaTech Algérie",
                "category": PartnerCategory.INSTALLER,
                "city": "Alger",
                "country": "Algérie",
                "description": "Bureau d'études et installation CVC, désenfumage et climatisation industrielle pour grands ensembles et tours d'affaires.",
                "website": "https://climatech-dz.com",
                "order": 1,
            },
            {
                "name": "Comptoir Électrique de l'Ouest",
                "category": PartnerCategory.DISTRIBUTOR,
                "city": "Oran",
                "country": "Algérie",
                "description": "Distributeur agréé exclusif Makel & FAN SAN Industrie sur la région Ouest (Oran, Mostaganem, Tlemcen, Sidi Bel Abbès).",
                "website": "https://ce-ouest-distribution.dz",
                "order": 2,
            },
            {
                "name": "Atlas Aéraulique Solutions",
                "category": PartnerCategory.INSTALLER,
                "city": "Constantine",
                "country": "Algérie",
                "description": "Intégrateur spécialisé dans le dépoussiérage industriel, la ventilation d'ateliers pharmaceutiques et agroalimentaires.",
                "website": "https://atlas-aerolique.com",
                "order": 3,
            },
            {
                "name": "Batimetal Ingénierie & Travaux",
                "category": PartnerCategory.CLIENT,
                "city": "Bab Ezzouar, Alger",
                "country": "Algérie",
                "description": "Client grand compte étatique pour la fourniture en volume de tourelles de désenfumage et coffrets électriques modulaires.",
                "website": "",
                "order": 4,
            },
            {
                "name": "Sétif Électro-Ventil Distribution",
                "category": PartnerCategory.DISTRIBUTOR,
                "city": "Sétif",
                "country": "Algérie",
                "description": "Stock permanent de turbines, gaines spiralées et appareillages électriques Makel pour les artisans et PME de l'Est.",
                "website": "",
                "order": 5,
            },
            {
                "name": "Sahara Fluides & Énergie",
                "category": PartnerCategory.INSTALLER,
                "city": "Hassi Messaoud",
                "country": "Algérie",
                "description": "Fournisseur certifié pour la maintenance aéraulique et les systèmes de pressurisation des bases de vie pétrolières.",
                "website": "",
                "order": 6,
            },
        ]

        # Supprimer anciens partenaires génériques et recréer les propres
        Partner.objects.all().delete()
        for pdata in partners_data:
            Partner.objects.create(
                name=pdata["name"],
                category=pdata["category"],
                city=pdata["city"],
                country=pdata["country"],
                description=pdata["description"],
                website=pdata.get("website", ""),
                order=pdata["order"],
                is_active=True,
            )
            self.stdout.write(f"   [+] Partenaire ajouté: {pdata['name']} ({pdata['city']})")

        # Ajouter un message de contact de démonstration pour que l'admin ait de vraies données
        if not ContactMessage.objects.exists():
            ContactMessage.objects.create(
                name="Karim Mansouri",
                email="k.mansouri@algerie-agro.com",
                phone="+213 550 42 19 88",
                company="Groupe Agro-Industrie Blida",
                subject="Demande de devis — 4 tourelles de désenfumage F400 120 et réseau d'extraction",
                message=(
                    "Bonjour,\n\n"
                    "Nous aménageons actuellement une nouvelle unité de transformation de 3 200 m² à la Zone Industrielle de Beni Mered (Blida).\n"
                    "Nous sollicitons votre meilleure offre technique et financière pour :\n"
                    "- 4 tourelles de toiture de désenfumage certifiées F400 120 (débit ~18 000 m³/h chacune)\n"
                    "- 6 caissons d'extraction insonorisés pour les ateliers de conditionnement\n"
                    "- 2 armoires de commande et protection électrique équipées en appareillage Makel.\n\n"
                    "Dans l'attente de votre réponse, merci de joindre vos fiches techniques.\n\n"
                    "Cordialement,\n"
                    "Karim Mansouri — Directeur Technique"
                ),
                is_read=False,
            )
            self.stdout.write("   [+] Message de test client créé dans la messagerie.")

        if not CMSPage.objects.exists():
            html_init, css_init = _get_cms_starter_content("technical_norm")
            CMSPage.objects.create(
                title="Certifications & Normes F400",
                slug="certifications-normes-f400",
                meta_description="Homologations industrielles, normes désenfumage F400 120 EN 12101-3 et certification électrique Makel.",
                layout_mode="site_layout",
                html_content=html_init,
                css_content=css_init,
                is_published=True,
                show_in_nav=False,
                show_in_footer=True,
                nav_order=10,
            )
            self.stdout.write("   [+] Page CMS d'exemple créée (Certifications & Normes F400).")

        self.stdout.write(self.style.SUCCESS("TOUTES LES DONNÉES INDUSTRIELLES ONT ÉTÉ ENRICHIES AVEC SUCCÈS !"))

