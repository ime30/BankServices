"""
PARTIE A — Programmation impérative
===================================

Le style impératif décrit *pas à pas* COMMENT obtenir un résultat :
  - des variables dont on modifie l'état (affectations successives) ;
  - des conditions (if / elif / else) pour accepter ou refuser une opération ;
  - des structures répétitives (for / while) pour parcourir une collection.

Ces fonctions constituent le « moteur bas niveau » des règles de gestion.
Elles sont réutilisées par le module procédural (Partie B), lui‑même utilisé
par les classes métier (Partie C).

Exemple de l'énoncé : un compte possède 50 000 DA, le client demande un
retrait de 12 000 DA -> voir `exemple_enonce()` (python -m backend.paradigmes.imperatif).
"""
from decimal import Decimal

# Types d'opérations qui augmentent / diminuent le solde
TYPES_CREDIT = ("DEPOT", "VIREMENT_RECU")
TYPES_DEBIT = ("RETRAIT", "VIREMENT_EMIS")


def calculer_solde_imperatif(solde_initial, operations):
    """Règle de calcul du solde : on part du solde initial et on applique,
    une par une, chaque opération (boucle while + conditions)."""
    solde = Decimal(str(solde_initial))
    i = 0
    while i < len(operations):
        operation = operations[i]
        montant = Decimal(str(operation["montant"]))
        if operation["type"] in TYPES_CREDIT:
            solde = solde + montant
        elif operation["type"] in TYPES_DEBIT:
            solde = solde - montant
        # tout autre type est ignoré (aucun effet sur le solde)
        i = i + 1
    return solde


def verifier_retrait_imperatif(solde, montant, decouvert_autorise=0):
    """Vérifie si le montant d'un retrait est valide.
    Retourne un couple (valide: bool, message: str)."""
    solde = Decimal(str(solde))
    montant = Decimal(str(montant))
    decouvert = Decimal(str(decouvert_autorise))

    if montant <= 0:
        return False, "Le montant du retrait doit être strictement positif."

    disponible = solde + decouvert
    if montant > disponible:
        manque = montant - disponible
        if decouvert > 0:
            return False, (f"Solde insuffisant : le retrait dépasse le découvert autorisé "
                           f"({decouvert:.2f} DA). Il manque {manque:.2f} DA.")
        return False, f"Solde insuffisant : il manque {manque:.2f} DA pour effectuer ce retrait."

    return True, "Retrait autorisé."


def traiter_retrait_imperatif(solde, montant, decouvert_autorise=0):
    """Accepte ou refuse un retrait et calcule le nouveau solde.
    Produit aussi une trace détaillée des étapes (utilisée par le simulateur web)."""
    etapes = []
    solde = Decimal(str(solde))
    montant = Decimal(str(montant))
    decouvert = Decimal(str(decouvert_autorise))

    etapes.append(f"1. Lecture du solde actuel : {solde:.2f} DA")
    etapes.append(f"2. Montant demandé : {montant:.2f} DA")
    etapes.append(f"3. Découvert autorisé : {decouvert:.2f} DA "
                  f"-> disponible = {solde + decouvert:.2f} DA")

    valide, message = verifier_retrait_imperatif(solde, montant, decouvert)
    if valide:
        nouveau_solde = solde - montant
        etapes.append(f"4. Condition vérifiée ({montant:.2f} <= {solde + decouvert:.2f}) : opération ACCEPTÉE")
        etapes.append(f"5. Nouveau solde = {solde:.2f} - {montant:.2f} = {nouveau_solde:.2f} DA")
        accepte = True
    else:
        nouveau_solde = solde
        etapes.append(f"4. Condition non vérifiée : opération REFUSÉE ({message})")
        etapes.append(f"5. Le solde reste inchangé : {solde:.2f} DA")
        accepte = False

    return {
        "accepte": accepte,
        "ancien_solde": solde,
        "montant": montant,
        "nouveau_solde": nouveau_solde,
        "message": message,
        "etapes": etapes,
    }


def calculer_totaux_imperatif(operations):
    """Parcourt une collection d'opérations (boucle for) pour calculer des totaux."""
    total_depots = Decimal("0")
    total_retraits = Decimal("0")
    total_virements_emis = Decimal("0")
    total_virements_recus = Decimal("0")
    nombre = 0

    for operation in operations:
        montant = Decimal(str(operation["montant"]))
        type_op = operation["type"]
        if type_op == "DEPOT":
            total_depots += montant
        elif type_op == "RETRAIT":
            total_retraits += montant
        elif type_op == "VIREMENT_EMIS":
            total_virements_emis += montant
        elif type_op == "VIREMENT_RECU":
            total_virements_recus += montant
        nombre += 1

    return {
        "total_depots": total_depots,
        "total_retraits": total_retraits,
        "total_virements_emis": total_virements_emis,
        "total_virements_recus": total_virements_recus,
        "nombre_operations": nombre,
    }


def exemple_enonce():
    """Exemple de l'énoncé : solde 50 000 DA, retrait de 12 000 DA."""
    resultat = traiter_retrait_imperatif(50000, 12000)
    for etape in resultat["etapes"]:
        print(etape)
    print("=> Résultat :", resultat["message"], f"Nouveau solde : {resultat['nouveau_solde']:.2f} DA")
    return resultat


if __name__ == "__main__":
    exemple_enonce()
