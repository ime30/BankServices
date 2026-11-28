"""Initialise la base SQLite avec des données FICTIVES (data/donnees_fictives.json).

Les opérations historiques (6 derniers mois) sont générées de façon
déterministe et passent par les MÊMES règles métier que l'application
(classe Banque) : les soldes sont donc toujours cohérents.

Usage : python -m backend.seed [--reset]
"""
import json
import random
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from backend.donnees.depot_sql import DepotSQL, chemin_base, ouvrir_connexion
from backend.poo.banque import Banque
from backend.poo.exceptions import BanqueErreur

FICHIER_DONNEES = Path(__file__).resolve().parents[1] / "data" / "donnees_fictives.json"


def peupler(banque, graine=2026, nombre_operations=140, maintenant=None):
    donnees = json.loads(FICHIER_DONNEES.read_text(encoding="utf-8"))
    alea = random.Random(graine)
    maintenant = maintenant or datetime.now().replace(microsecond=0)
    debut = maintenant - timedelta(days=180)

    comptes = []
    for i, c in enumerate(donnees["clients"]):
        client = banque.ajouter_client(c["nom"], c["prenom"], c["email"], c["telephone"], c["adresse"])
        for spec in c["comptes"]:
            date_ouverture = debut - timedelta(days=30 - i)
            compte = banque.creer_compte(client.id, spec["type"], spec["solde_initial"],
                                         spec.get("decouvert_autorise"), spec.get("taux_interet"),
                                         spec.get("plafond_retrait"), date=date_ouverture)
            comptes.append(compte)

    # dates triées pour un historique chronologique
    dates = sorted(debut + timedelta(seconds=alea.randint(0, 180 * 86400)) for _ in range(nombre_operations))
    reussies = refusees = 0
    for date_op in dates:
        date_op = date_op.replace(hour=alea.randint(8, 18))
        compte = alea.choice(comptes)
        tirage = alea.random()
        try:
            if tirage < 0.40:
                montant = Decimal(alea.randrange(2000, 90000, 500))
                banque.deposer(compte.id, montant, alea.choice(donnees["libelles"]["DEPOT"]), date_op)
            elif tirage < 0.78:
                montant = Decimal(alea.randrange(1000, 45000, 500))
                banque.retirer(compte.id, montant, alea.choice(donnees["libelles"]["RETRAIT"]), date_op)
            else:
                destination = alea.choice([c for c in comptes if c.id != compte.id])
                montant = Decimal(alea.randrange(2000, 40000, 1000))
                banque.virer(compte.id, destination.id, montant, alea.choice(donnees["libelles"]["VIREMENT"]), date_op)
            reussies += 1
        except BanqueErreur:
            refusees += 1  # opération refusée par les règles métier : non enregistrée
    return {"clients": len(donnees["clients"]), "comptes": len(comptes),
            "operations_generees": reussies, "operations_refusees": refusees}


def initialiser(reset=False, chemin=None):
    chemin = Path(chemin) if chemin else chemin_base()
    if reset and chemin.exists():
        chemin.unlink()
    depot = DepotSQL(ouvrir_connexion(chemin))
    try:
        banque = Banque(depot)
        if banque.rechercher_clients():
            return None  # déjà peuplée
        return peupler(banque)
    finally:
        depot.fermer()


if __name__ == "__main__":
    resultat = initialiser(reset="--reset" in sys.argv)
    if resultat is None:
        print(f"La base {chemin_base()} contient déjà des données (utilisez --reset pour la régénérer).")
    else:
        print(f"Base initialisée : {chemin_base()}")
        print(f"  {resultat['clients']} clients, {resultat['comptes']} comptes, "
              f"{resultat['operations_generees']} opérations historiques "
              f"({resultat['operations_refusees']} refusées par les règles métier, non enregistrées).")
