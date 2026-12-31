from django.shortcuts import redirect


class SubdomainRoutingMiddleware:
    """
    Middleware qui sépare rigoureusement les sous-domaines :
    1. 'panel.fansan-industrie.com' :
       - Affiche exclusivement l'interface Django Admin à la racine.
    2. 'backend.fansan-industrie.com' :
       - Affiche le Dashboard de Santé Système (Health Check & Vitesse de chargement des APIs).
    3. 'fansan-industrie.com/admin' :
       - Redirige automatiquement vers 'https://panel.fansan-industrie.com/'.
    4. 'fansan-industrie.com' :
       - Affiche le site web public (Accueil, Catalogue, Partenaires, Contact).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host().split(":")[0].lower()

        # 1. Sous-domaine PANEL -> Django Admin
        if host in ("panel.fansan-industrie.com", "www.panel.fansan-industrie.com", "panel.localhost"):
            request.urlconf = "fansan.panel_urls"

        # 2. Sous-domaine BACKEND -> Health Check & API Performance
        elif host in ("backend.fansan-industrie.com", "www.backend.fansan-industrie.com", "backend.localhost"):
            request.urlconf = "fansan.backend_urls"

        # 3. Accès /admin sur le site principal -> Redirection vers le sous-domaine panel
        elif request.path.startswith("/admin"):
            return redirect("https://panel.fansan-industrie.com/")

        return self.get_response(request)


class PublicCacheControlMiddleware:
    """
    Middleware d'optimisation HTTP et accélération Nginx Reverse-Proxy :
    - Pages publiques en GET (visiteurs anonymes) : Cache-Control public pour mise en cache Nginx & Navigateur
    - Pages privées (panel admin, POST, staff connecté) : no-cache strict
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        host = request.get_host().split(":")[0].lower()
        is_private = (
            request.path.startswith(("/panel", "/direction", "/admin", "/backend"))
            or host.startswith(("panel.", "backend."))
            or request.method not in ("GET", "HEAD")
            or (hasattr(request, "user") and request.user.is_authenticated)
        )

        if is_private:
            response["Cache-Control"] = "private, no-cache, no-store, must-revalidate"
            response["Pragma"] = "no-cache"
        elif response.status_code == 200:
            response["Cache-Control"] = "public, max-age=300, stale-while-revalidate=60"
            if "Pragma" in response.headers:
                del response.headers["Pragma"]
            response["Vary"] = "Accept-Encoding"

        return response
