"""
PARTIE B — Programmation procédurale
====================================

Le problème est décomposé en fonctions réutilisables, chacune avec des
paramètres clairement définis et un résultat exploitable (valeur de retour).
Les fonctions s'appellent entre elles (effectuerRetrait -> verifierMontant ->
convertirMontant ...) et s'appuient sur le moteur impératif (Partie A).

Les noms camelCase reprennent exactement ceux demandés dans l'énoncé :
calculerSolde(), verifierMontant(), effectuerDepot(), effectuerRetrait(),
calculerTotalOperations().

Précision monétaire : on utilise `decimal.Decimal` (jamais float) arrondi au
centime, et les montants sont stockés en base en centimes (entiers).
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from backend.paradigmes.imperatif import (
    calculer_solde_imperatif,
    calculer_totaux_imperatif,
    traiter_retrait_imperatif,
)

CENTIME = Decimal("0.01")
MONTANT_MAXIMUM = Decimal("100000000.00")  # 100 millions DA par opération


# ---------------------------------------------------------------- utilitaires
def convertirMontant(valeur):
    """Convertit une valeur (str, int, float, Decimal) en Decimal.
    Retourne None si la conversion est impossible."""
    if valeur is None or isinstance(valeur, bool):
        return None
    try:
        texte = str(valeur).strip().replace(" ", "").replace(",", ".")
        montant = Decimal(texte)
    except (InvalidOperation, ValueError):
        return None
    if not montant.is_finite():
        return None
    return montant


def arrondirMontant(montant):
    """Arrondit un montant au centime (arrondi bancaire classique)."""
    return Decimal(montant).quantize(CENTIME, rounding=ROUND_HALF_UP)


def enCentimes(montant):
    """Decimal -> entier en centimes (représentation stockée en base)."""
    return int(arrondirMontant(montant) * 100)


def depuisCentimes(centimes):
    """Entier en centimes -> Decimal en DA."""
    return (Decimal(int(centimes)) / 100).quantize(CENTIME)


def formaterMontant(montant):
    """Formate un montant : 50000 -> '50 000,00 DA'."""
    montant = arrondirMontant(montant)
    signe = "-" if montant < 0 else ""
    entier, decimales = f"{abs(montant):.2f}".split(".")
    groupes = []
    while len(entier) > 3:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    groupes.insert(0, entier)
    return f"{signe}{' '.join(groupes)},{decimales} DA"


# ------------------------------------------------------ fonctions de l'énoncé
def verifierMontant(montant):
    """Vérifie qu'un montant est exploitable pour une opération financière.
    Retourne (valide: bool, montant_normalise: Decimal | None, message: str)."""
    valeur = convertirMontant(montant)
    if valeur is None:
        return False, None, "Le montant saisi n'est pas un nombre valide."
    if valeur <= 0:
        return False, None, "Le montant doit être strictement positif."
    if valeur != valeur.quantize(CENTIME):
        return False, None, "Le montant ne peut pas avoir plus de 2 décimales (centimes)."
    if valeur > MONTANT_MAXIMUM:
        return False, None, f"Le montant dépasse le maximum autorisé par opération ({formaterMontant(MONTANT_MAXIMUM)})."
    return True, arrondirMontant(valeur), "Montant valide."


def calculerSolde(solde_initial, operations):
    """Calcule le solde final à partir d'un solde initial et d'une liste
    d'opérations [{'type': 'DEPOT', 'montant': ...}, ...]."""
    return arrondirMontant(calculer_solde_imperatif(solde_initial, operations))


def effectuerDepot(solde, montant):
    """Effectue un dépôt (sans effet de bord) et retourne un résultat exploitable :
    {'succes', 'ancien_solde', 'montant', 'nouveau_solde', 'message'}."""
    solde = arrondirMontant(solde)
    valide, montant_ok, message = verifierMontant(montant)
    if not valide:
        return {"succes": False, "ancien_solde": solde, "montant": None,
                "nouveau_solde": solde, "message": message}
    nouveau_solde = solde + montant_ok
    return {"succes": True, "ancien_solde": solde, "montant": montant_ok,
            "nouveau_solde": nouveau_solde,
            "message": f"Dépôt de {formaterMontant(montant_ok)} effectué. Nouveau solde : {formaterMontant(nouveau_solde)}."}


def effectuerRetrait(solde, montant, decouvert_autorise=0):
    """Effectue un retrait en vérifiant le montant puis la disponibilité du solde
    (découvert éventuel compris). Retourne le même format que effectuerDepot."""
    solde = arrondirMontant(solde)
    valide, montant_ok, message = verifierMontant(montant)
    if not valide:
        return {"succes": False, "ancien_solde": solde, "montant": None,
                "nouveau_solde": solde, "message": message}

    resultat = traiter_retrait_imperatif(solde, montant_ok, decouvert_autorise)
    if not resultat["accepte"]:
        return {"succes": False, "ancien_solde": solde, "montant": montant_ok,
                "nouveau_solde": solde, "message": resultat["message"]}
    nouveau_solde = arrondirMontant(resultat["nouveau_solde"])
    return {"succes": True, "ancien_solde": solde, "montant": montant_ok,
            "nouveau_solde": nouveau_solde,
            "message": f"Retrait de {formaterMontant(montant_ok)} effectué. Nouveau solde : {formaterMontant(nouveau_solde)}."}


def calculerTotalOperations(operations, type_operation=None):
    """Calcule le montant total des opérations, éventuellement d'un seul type.
    Sans type : retourne le dictionnaire complet des totaux par catégorie."""
    totaux = calculer_totaux_imperatif(operations)
    if type_operation is None:
        return {cle: (arrondirMontant(v) if isinstance(v, Decimal) else v) for cle, v in totaux.items()}
    correspondance = {
        "DEPOT": "total_depots",
        "RETRAIT": "total_retraits",
        "VIREMENT_EMIS": "total_virements_emis",
        "VIREMENT_RECU": "total_virements_recus",
    }
    if type_operation not in correspondance:
        raise ValueError(f"Type d'opération inconnu : {type_operation}")
    return arrondirMontant(totaux[correspondance[type_operation]])
