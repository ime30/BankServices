"""
PARTIE D — Programmation fonctionnelle
======================================

Fonctions PURES : elles ne modifient jamais leurs données d'entrée, n'ont aucun
effet de bord (pas d'accès base de données, pas d'affichage) et retournent
toujours le même résultat pour les mêmes arguments.

Outils utilisés : filter() pour sélectionner, map() pour transformer,
functools.reduce() pour agréger, ainsi que la composition de fonctions.
Les collections renvoyées sont des tuples (immuables).
"""
from datetime import date, datetime
from decimal import Decimal
from functools import reduce

LIBELLES_TYPES = {
    "DEPOT": "Dépôt",
    "RETRAIT": "Retrait",
    "VIREMENT_EMIS": "Virement émis",
    "VIREMENT_RECU": "Virement reçu",
}
TYPES_CREDIT = frozenset({"DEPOT", "VIREMENT_RECU"})

# Barème (fictif) des frais bancaires simulés — donnée immuable
BAREME_FRAIS = {
    "tenue_compte_mensuelle": {"COURANT": Decimal("150.00"), "EPARGNE": Decimal("0.00")},
    "par_retrait": Decimal("20.00"),
    "virement_taux": Decimal("0.005"),       # 0,5 % du montant
    "virement_minimum": Decimal("50.00"),
    "virement_maximum": Decimal("500.00"),
}


# --------------------------------------------------------------- composition
def composer(*fonctions):
    """composer(f, g, h)(x) == h(g(f(x))) — pipeline de transformations."""
    return lambda valeur: reduce(lambda acc, f: f(acc), fonctions, valeur)


def _montant(operation):
    return Decimal(str(operation["montant"]))


def _jour(operation):
    valeur = operation["date"]
    return valeur.date() if isinstance(valeur, datetime) else date.fromisoformat(str(valeur)[:10])


# ---------------------------------------------------------------- filter()
def filtrer_par_type(operations, type_operation):
    """Sélectionne les opérations d'un type donné."""
    return tuple(filter(lambda op: op["type"] == type_operation, operations))


def filtrer_par_types(operations, types):
    types = frozenset(types)
    return tuple(filter(lambda op: op["type"] in types, operations))


def filtrer_par_periode(operations, debut=None, fin=None):
    """Sélectionne les opérations comprises entre deux dates (incluses)."""
    debut = date.fromisoformat(str(debut)) if debut else date.min
    fin = date.fromisoformat(str(fin)) if fin else date.max
    return tuple(filter(lambda op: debut <= _jour(op) <= fin, operations))


# ------------------------------------------------------------------- map()
def montant_signe(operation):
    """Montant positif pour un crédit, négatif pour un débit."""
    return _montant(operation) if operation["type"] in TYPES_CREDIT else -_montant(operation)


def vers_affichage(operation):
    """Transforme UNE opération en donnée d'affichage (nouveau dictionnaire)."""
    signe = montant_signe(operation)
    return {
        **operation,
        "libelle_type": LIBELLES_TYPES.get(operation["type"], operation["type"]),
        "sens": "credit" if signe > 0 else "debit",
        "montant_signe": f"{signe:+.2f}",
    }


def transformer_pour_affichage(operations):
    """Transforme les opérations en données d'affichage avec map()."""
    return tuple(map(vers_affichage, operations))


# ---------------------------------------------------------------- reduce()
def somme_montants(operations):
    """Montant cumulé d'une collection d'opérations."""
    return reduce(lambda total, op: total + _montant(op), operations, Decimal("0.00"))


def totaux_par_type(operations):
    """{'DEPOT': Decimal, 'RETRAIT': Decimal, ...} — accumulateur reconstruit (immuable)."""
    depart = {t: Decimal("0.00") for t in LIBELLES_TYPES}
    return reduce(lambda acc, op: {**acc, op["type"]: acc.get(op["type"], Decimal("0.00")) + _montant(op)},
                  operations, depart)


def regrouper_par_mois(operations):
    """{'2026-11': {'credits': Decimal, 'debits': Decimal}, ...}."""
    def ajouter(acc, op):
        mois = str(op["date"])[:7]
        courant = acc.get(mois, {"credits": Decimal("0.00"), "debits": Decimal("0.00")})
        cle = "credits" if op["type"] in TYPES_CREDIT else "debits"
        return {**acc, mois: {**courant, cle: courant[cle] + _montant(op)}}
    return reduce(ajouter, operations, {})


def statistiques(operations):
    """Statistiques complètes calculées par composition de fonctions pures."""
    par_type = totaux_par_type(operations)
    credits = somme_montants(filtrer_par_types(operations, TYPES_CREDIT))
    debits = somme_montants(filtrer_par_types(operations, {"RETRAIT", "VIREMENT_EMIS"}))
    montants = tuple(map(_montant, operations))
    return {
        "nombre_operations": len(operations),
        "total_depots": par_type["DEPOT"],
        "total_retraits": par_type["RETRAIT"],
        "total_virements_emis": par_type["VIREMENT_EMIS"],
        "total_virements_recus": par_type["VIREMENT_RECU"],
        "total_credits": credits,
        "total_debits": debits,
        "flux_net": credits - debits,
        "plus_grosse_operation": reduce(max, montants, Decimal("0.00")),
        "montant_moyen": (sum(montants, Decimal("0")) / len(montants)).quantize(Decimal("0.01")) if montants else Decimal("0.00"),
    }


# ------------------------------------------------- frais bancaires (pures)
def frais_virement(montant, bareme=BAREME_FRAIS):
    """Frais d'un virement : 0,5 % borné entre un minimum et un maximum."""
    brut = (Decimal(str(montant)) * bareme["virement_taux"]).quantize(Decimal("0.01"))
    return min(max(brut, bareme["virement_minimum"]), bareme["virement_maximum"])


def calculer_frais(operations, type_compte, nombre_mois=1, bareme=BAREME_FRAIS):
    """Calcule les frais bancaires simulés d'un compte. Fonction pure :
    ni les opérations, ni le barème ne sont modifiés."""
    tenue = bareme["tenue_compte_mensuelle"].get(type_compte, Decimal("0.00")) * nombre_mois
    frais_retraits = len(filtrer_par_type(operations, "RETRAIT")) * bareme["par_retrait"]
    frais_virements = reduce(lambda acc, op: acc + frais_virement(op["montant"], bareme),
                             filtrer_par_type(operations, "VIREMENT_EMIS"), Decimal("0.00"))
    return {
        "tenue_de_compte": tenue,
        "retraits": frais_retraits,
        "virements": frais_virements,
        "total": tenue + frais_retraits + frais_virements,
    }


def appliquer_frais_pur(compte, montant_frais):
    """Version PURE : retourne un NOUVEAU compte, l'original est intact."""
    return {**compte, "solde": Decimal(str(compte["solde"])) - Decimal(str(montant_frais))}


def appliquer_frais_impur(compte, montant_frais):
    """CONTRE-EXEMPLE (Question D) : modifie directement l'état du compte reçu
    en paramètre -> effet de bord. N'est utilisé que dans les tests."""
    compte["solde"] = Decimal(str(compte["solde"])) - Decimal(str(montant_frais))
    return compte


def interets_annuels(solde, taux_pourcent):
    """Intérêts simulés d'un compte épargne sur un an."""
    return (Decimal(str(solde)) * Decimal(str(taux_pourcent)) / 100).quantize(Decimal("0.01"))
