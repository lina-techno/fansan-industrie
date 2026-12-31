# FAN SAN Industrie — Catalogue industriel

## Accès aux deux versions

| Version | Lien | Description |
|---|---|---|
| **Production client — site officiel** | [fansan-industrie.com](https://fansan-industrie.com) | Site commercial d'origine, sur l'hébergement du client. |
| **Démonstration portfolio — Vercel** | [fansan-industrie-lina-a760.vercel.app](https://fansan-industrie-lina-a760.vercel.app) | Vitrine indépendante, sans données client ni fonctions transactionnelles. |

> La version Vercel ne remplace pas le site officiel ; aucun changement DNS n'a été effectué.

## Présentation

Site vitrine avec catalogue, catégories, partenaires, gestion de contenu et panneau administratif.

## Stack technique

Python, Django, templates HTML, CSS, SQLite (développement), WhiteNoise, Pillow.

## Installation locale (application complète)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=True
python manage.py migrate
python manage.py seed_catalog
python manage.py runserver
```

## Architecture

- Sources applicatives originales, sans données clients ni secrets d’exploitation.
- `demo/` : vitrine de portfolio autonome, sans collecte, paiement ou accès administrateur.
- `vercel.json` : publication de la vitrine uniquement.

## Déploiement

Le domaine officiel reste sur son hébergement actuel. La démonstration Vercel ne le remplace pas.

Le déploiement Django complet nécessite une base durable, un SECRET_KEY fourni via l’environnement, un stockage médias et une configuration de production. Le fichier SQLite d’origine et les rapports opérationnels sont exclus. Les images de catalogue d’origine ne sont pas incluses dans cette version publique.

Pour visualiser la vitrine localement : `python -m http.server 8000 --directory demo`.

Les photographies de personnes non validées ont été retirées et remplacées par le visuel produit.

Les visuels binaires non validés ne sont pas importés dans GitHub. Le catalogue et la vitrine utilisent une identité textuelle et un visuel de remplacement ; les médias commerciaux autorisés devront être réinstallés séparément.
