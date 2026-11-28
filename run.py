"""Lance BankServices en une commande : python run.py [--reset] [--port 8000] [--no-browser]

1. crée et peuple la base SQLite (données fictives) si elle n'existe pas ;
2. démarre le serveur FastAPI (Uvicorn) ;
3. ouvre l'application dans le navigateur.
"""
import argparse
import threading
import webbrowser

import uvicorn

from backend.seed import initialiser


def main():
    parser = argparse.ArgumentParser(description="Démarre l'application BankServices")
    parser.add_argument("--reset", action="store_true", help="régénère la base de données fictive")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true", help="n'ouvre pas le navigateur")
    args = parser.parse_args()

    resultat = initialiser(reset=args.reset)
    if resultat:
        print(f"[BankServices] Base créée : {resultat['clients']} clients, {resultat['comptes']} comptes, "
              f"{resultat['operations_generees']} opérations fictives.")

    url = f"http://127.0.0.1:{args.port}"
    print(f"[BankServices] Application disponible sur {url}  (Ctrl+C pour arrêter)")
    if not args.no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run("backend.api.main:app", host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
